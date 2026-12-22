"""Find the provisions that answer a question, as the law stood on a given day.

Four methods, so they can be compared (see evaluation/results.md). The app uses rerank.
  keyword  words in common, using Postgres full-text search
  vector   similar meaning, using embeddings
  hybrid   both lists merged; worse than vector alone here, so the app does not use it
  rerank   vector, then a second model reads and re-orders the best candidates
"""
import re
from dataclasses import dataclass
from datetime import date

from .config import CANDIDATES

MODES = ("keyword", "vector", "hybrid", "rerank")
IN_FORCE = """valid_from <= %(day)s AND (valid_to IS NULL OR valid_to > %(day)s)
              AND (%(laws)s::text[] IS NULL OR law = ANY(%(laws)s))"""
COLUMNS = "ref, law, law_name, article, title, context, text, valid_from, valid_to, older, source, note"

# Words that say nothing about the subject. Postgres has no such list for our language.
STOP_WORDS = set("""a ako ali bez bi bih bio biti će da dok do dobijam ga gdje i ih ili im imam ima iz je
jesam jesu još kad kada kako kao ko koja koje koji koliko kolika koliki li me mene meni mi mogu može moj
moja moje moram moraju mu na nakon ne neki nešto ni nije o od on ovo po prije pri s sa sad sam se smije
smiju su šta što ta te to tog u uz za zbog znači""".split())


@dataclass
class Hit:
    ref: str
    law: str
    law_name: str
    article: str
    title: str
    context: str
    text: str
    valid_from: date
    valid_to: date | None
    older: bool
    source: str
    note: str | None
    score: float


class Search:
    def __init__(self, conn, embed, rerank_scores):
        self.conn, self.embed, self.rerank_scores = conn, embed, rerank_scores
        self.laws: list[str] | None = None      # None means all laws

    def only(self, laws: list[str]) -> "Search":
        """The same search, limited to some laws."""
        other = Search(self.conn, self.embed, self.rerank_scores)
        other.laws = laws
        return other

    def __call__(self, question: str, day: date, mode: str = "rerank", limit: int = 10) -> list[Hit]:
        if mode == "keyword":
            return self._keyword(question, day, limit)
        if mode == "vector":
            return self._vector(question, day, limit)
        if mode == "hybrid":
            return merge(self._keyword(question, day, 30), self._vector(question, day, 30))[:limit]
        if mode == "rerank":
            return self._rerank(question, self._vector(question, day, CANDIDATES))[:limit]
        raise ValueError(f"unknown mode {mode}")

    def whole_articles(self, hits: list[Hit], day: date) -> list[Hit]:
        """Add the other stavovi of the articles we found. A rule and its exception are
        often in different stavovi, and search may only find one of them. Of a long
        list (the fines), only the points that were found are kept."""
        found = {h.ref: h for h in hits}
        articles = list(dict.fromkeys(f"{h.law} {h.article}" for h in hits))    # best article first
        rows = self._query(
            "SELECT {columns}, 0.0 AS score FROM provisions"
            " WHERE law || ' ' || article = ANY(%(articles)s) AND {in_force} ORDER BY id",
            articles=articles, day=day)
        rows = [found.get(r.ref, r) for r in rows if r.ref in found or " t. " not in r.ref]
        return sorted(rows, key=lambda r: articles.index(f"{r.law} {r.article}"))

    def _keyword(self, question, day, limit):
        words = [w for w in re.findall(r"\w+", question.lower()) if w not in STOP_WORDS]
        # Any shared word counts, not all of them: people don't use the law's wording.
        return self._query(
            "SELECT {columns}, ts_rank(words, query) AS score FROM provisions,"
            " (SELECT string_agg(plainto_tsquery('serbian', w)::text, ' | ')::tsquery AS query"
            "  FROM unnest(%(words)s::text[]) AS w) AS q"
            " WHERE words @@ query AND {in_force} ORDER BY score DESC, id LIMIT %(limit)s",
            words=words, day=day, limit=limit)

    def _vector(self, question, day, limit):
        return self._query(
            "SELECT {columns}, 1 - (embedding <=> %(vector)s::vector) AS score FROM provisions"
            " WHERE {in_force} ORDER BY score DESC, id LIMIT %(limit)s",
            vector=str(self.embed([question])[0].tolist()), day=day, limit=limit)

    def _rerank(self, question, hits):
        if not hits:
            return []
        texts = [f"{h.context}\n{h.text}" for h in hits]
        for hit, score in zip(hits, self.rerank_scores(question, texts)):
            hit.score = score
        return sorted(hits, key=lambda h: -h.score)

    def _query(self, sql, **params):
        params["laws"] = self.laws
        rows = self.conn.execute(sql.format(columns=COLUMNS, in_force=IN_FORCE), params).fetchall()
        return [Hit(*row) for row in rows]


def merge(*lists: list[Hit], k: int = 60) -> list[Hit]:
    """Reciprocal rank fusion. The two methods' scores can't be compared, but their
    positions can: each list gives a hit 1 / (k + position)."""
    points: dict[str, float] = {}
    hits: dict[str, Hit] = {}
    for hits_in_list in lists:
        for position, hit in enumerate(hits_in_list, start=1):
            points[hit.ref] = points.get(hit.ref, 0) + 1 / (k + position)
            hits.setdefault(hit.ref, hit)
    for ref, hit in hits.items():
        hit.score = points[ref]
    return sorted(hits.values(), key=lambda h: -h.score)
