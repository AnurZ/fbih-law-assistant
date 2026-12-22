"""Turn the law into the pieces we search: one per stav.

The one exception is a stav with a very long list. The fines in član 171. have 73
points on different subjects, so each point becomes its own piece."""
from dataclasses import dataclass
from datetime import date

from .versions import Version

LONG_LIST = 20


@dataclass
class Chunk:
    ref: str                    # "38(1)" or "171(1) t. 53", the id used in citations
    article: str
    title: str
    context: str                # what the text is about, when it doesn't say so itself
    text: str
    valid_from: date
    valid_to: date | None
    source: str
    note: str | None

    def search_text(self) -> str:
        """What the search models read."""
        return f"{self.context}\n{self.text}" if self.context else self.text


def make_chunks(versions: list[Version]) -> list[Chunk]:
    chunks = []
    for v in versions:
        a = v.article
        for p in a.paragraphs:
            ref = a.number + (f"({p.number})" if p.number else "")
            if len(p.points) > LONG_LIST:
                parts = [(f"{ref} t. {label}", f"{p.text} {label}. {text}")
                         for label, text in p.points.items()]
            else:
                parts = [(ref, p.full_text())]
            # Articles added later have no title. "Ne može biti mlađe od 18" is only
            # clear next to stav 1, which says the article is about students.
            context = a.title or (a.paragraphs[0].text if p is not a.paragraphs[0] else "")
            chunks += [Chunk(r, a.number, a.title, context, t, v.valid_from, v.valid_to, v.source, v.note)
                       for r, t in parts]
    return chunks


def same_provision(ref: str, accepted: str) -> bool:
    """'171(1) t. 53' and '171(1)' both match the accepted answer '171(1)'."""
    return ref.split(" t. ")[0] == accepted
