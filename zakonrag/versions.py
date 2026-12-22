"""Apply the amendments in order and keep every version of every article."""
import copy
import re
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml

from .parser import LETTERS, OPTIONAL, Article, Paragraph, parse_law, parse_quoted_article
from .pdf_text import read_lines

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class Law:
    id: str                     # used in citations, for example ZR
    name: str
    topic: str
    area: str                   # FBiH or BiH
    titles: str
    unnumbered: bool = False
    repairs: tuple = ()         # see letters and words in laws.yaml
    skip: str | None = None
    stop: str | None = None

    def lines(self, file: str) -> list[str]:
        lines = read_lines(DATA / self.id / "raw" / file, dict(self.repairs))
        if self.skip:
            lines = [line for line in lines if not re.match(self.skip, line)]
        if self.stop:
            lines = lines[:next((i for i, line in enumerate(lines) if re.match(self.stop, line)), None)]
        return lines

    def read(self, name: str):
        return yaml.safe_load((DATA / self.id / f"{name}.yaml").read_text("utf-8"))


@lru_cache(maxsize=1)
def laws() -> dict[str, Law]:
    rows = yaml.safe_load((DATA / "laws.yaml").read_text("utf-8"))
    for r in rows:
        r["repairs"] = (*r.pop("letters", {}).items(), *r.pop("words", {}).items())     # letters first
    return {r["id"]: Law(**r) for r in rows}


@dataclass
class Version:
    law: Law
    article: Article
    valid_from: date
    valid_to: date | None       # first day it NO LONGER applies; None = still in force
    source: str                 # Službene novine number that created this version
    older: bool = False         # already in force before valid_from, the app just starts there
    ended_by: str | None = None
    note: str | None = None

    def applies_on(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)


def article_range(spec: str) -> list[str]:
    first, _, last = spec.partition("-")
    return [str(n) for n in range(int(first), int(last or first) + 1)]


def replace_exactly(text: str, old: str, new: str, times: int, where: str) -> str:
    if text.count(old) != times:
        raise ValueError(f"{where}: expected '{old}' {times}x, found {text.count(old)}x")
    return text.replace(old, new)


def label_order(label: str) -> int:
    return int(label) if label.isdigit() else LETTERS.index(label)


def shift_points(points: dict[str, str], at: str, text: str) -> dict[str, str]:
    """Insert a point and move the later ones up: 53 becomes 54, n becomes o."""
    if at.isdigit():
        following = lambda label: str(int(label) + 1)
    else:
        usual = [x for x in LETTERS if x not in OPTIONAL]
        following = lambda label: usual[usual.index(label) + 1]
    moved = {following(k) if label_order(k) >= label_order(at) else k: v for k, v in points.items()}
    moved[at] = text
    return dict(sorted(moved.items(), key=lambda kv: label_order(kv[0])))


def apply_change(article: Article, change: dict) -> None:
    where = f"član {article.number}"
    op, number = change["op"], change.get("paragraph")
    if op == "set_title":
        article.title = change["title"]
        return
    if op == "set_paragraph":
        new = Paragraph(number, change["text"], dict(change.get("points", {})))
        if number == 2 and [p.number for p in article.paragraphs] == [None]:
            article.paragraphs[0].number = 1        # the only stav becomes stav 1
        for i, p in enumerate(article.paragraphs):
            if p.number == number:
                article.paragraphs[i] = new
                return
        if article.paragraphs[-1].number != number - 1 and number + 1 not in [p.number for p in article.paragraphs]:
            raise ValueError(f"{where}: stav {number} would leave a gap")
        article.paragraphs.append(new)
        article.paragraphs.sort(key=lambda p: p.number)
        return

    if number is None and op in ("replace_text", "set_point"):
        # Written before the article got a second stav, so it means the first one.
        p = article.paragraphs[0]
    else:
        p = article.paragraph(number)
    if op == "replace_text":
        args = change["old"], change["new"], change.get("times", 1), where
        if point := change.get("point"):
            p.points[point] = replace_exactly(p.points[point], *args)
        else:
            p.text = replace_exactly(p.text, *args)
    elif op == "append_text":
        p.text += " " + change["text"]
    elif op == "delete_paragraph":
        if p is not article.paragraphs[-1]:
            raise ValueError(f"{where}: deleting stav {number} would leave a gap")
        article.paragraphs.remove(p)
    elif op == "move_paragraph":
        if change["to"] in [q.number for q in article.paragraphs]:
            raise ValueError(f"{where}: stav {change['to']} already exists")
        p.number = change["to"]
    elif op == "set_point":
        if change["point"] not in p.points:
            raise ValueError(f"{where}: no point {change['point']}")
        p.points[change["point"]] = change["text"]
    elif op == "add_point":
        if change["point"] in p.points:
            raise ValueError(f"{where}: point {change['point']} already exists")
        p.points[change["point"]] = change["text"]
    elif op == "insert_point":
        p.points = shift_points(p.points, str(change["point"]), change["text"])
    else:
        raise ValueError(f"unknown operation {op}")


def build(law_id: str) -> list[Version]:
    law = laws()[law_id]
    sources = {s["id"]: s for s in law.read("sources")}
    base = next(iter(sources.values()))
    history: dict[str, list[Version]] = {
        a.number: [Version(law, a, base["in_force"], None, base["id"], base.get("older", False))]
        for a in parse_law(law.lines(base["file"]), law.titles, law.unnumbered)
    }

    def new_version(number: str, day: date, source: str) -> Version:
        """The version to edit: one per article per act, even with several changes."""
        current = history[number][-1]
        if current.valid_to is not None:
            raise ValueError(f"{law_id} član {number} is no longer in force")
        if current.source == source and current.valid_from == day:
            return current
        current.valid_to, current.ended_by = day, source
        history[number].append(Version(law, copy.deepcopy(current.article), day, None, source))
        return history[number][-1]

    for act in law.read("amendments"):
        source = act["source"]
        day = act.get("date", sources[source]["in_force"])
        for change in act["changes"]:
            if change["op"] == "end":
                for number in article_range(change["articles"]):
                    current = history[number][-1]
                    if current.valid_to is not None:
                        raise ValueError(f"{law_id} član {number} already ended")
                    current.valid_to, current.ended_by = day, source
            elif change["op"] == "set_article":
                number = change["article"]
                if "text" in change:
                    article = Article(number, "", "", [Paragraph(None, change["text"])])
                else:
                    article = parse_quoted_article(law.lines(sources[source]["file"]), number)
                if number in history:
                    version = new_version(number, day, source)
                    article.chapter = version.article.chapter
                    version.article = article
                else:
                    before = history[change["after"]][-1].article
                    article.chapter = before.chapter
                    if law.titles == "group":
                        article.title = before.title
                    history[number] = [Version(law, article, day, None, source)]
            else:
                version = new_version(change["article"], day, source)
                if change["op"] == "note":
                    version.note = change["text"]
                else:
                    apply_change(version.article, change)

    def order(number: str):
        digits = number.rstrip("abcdefghijklmnopqrstuvwxyz")
        return int(digits), number[len(digits):]

    return [v for number in sorted(history, key=order) for v in history[number]]


@lru_cache(maxsize=1)
def build_all() -> list[Version]:
    return [v for law_id in laws() for v in build(law_id)]


def law_on(versions: list[Version], day: date) -> dict[str, Version]:
    """The articles of ONE law as they stood on that day."""
    return {v.article.number: v for v in versions if v.applies_on(day)}
