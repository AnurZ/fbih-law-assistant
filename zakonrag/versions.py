"""Apply the amendments in order and keep every version of every article."""
import copy
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from .parser import Article, Paragraph, parse_law, parse_quoted_article
from .pdf_text import read_lines

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass
class Version:
    article: Article
    valid_from: date
    valid_to: date | None       # first day it NO LONGER applies; None = still in force
    source: str                 # Službene novine number that created this version
    ended_by: str | None = None
    note: str | None = None

    def applies_on(self, day: date) -> bool:
        return self.valid_from <= day and (self.valid_to is None or day < self.valid_to)


def article_range(spec: str) -> list[str]:
    first, _, last = spec.partition("-")
    return [str(n) for n in range(int(first), int(last or first) + 1)]


def replace_once(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"{where}: expected '{old}' exactly once, found {text.count(old)}")
    return text.replace(old, new)


def apply_change(article: Article, change: dict) -> None:
    where = f"član {article.number}"
    op, number = change["op"], change.get("paragraph")
    if op == "set_paragraph":
        new = Paragraph(number, change["text"], dict(change.get("points", {})))
        for i, p in enumerate(article.paragraphs):
            if p.number == number:
                article.paragraphs[i] = new
                return
        if article.paragraphs[-1].number != number - 1:
            raise ValueError(f"{where}: stav {number} would leave a gap")
        article.paragraphs.append(new)
        return

    p = article.paragraph(number)
    if op == "replace_text":
        p.text = replace_once(p.text, change["old"], change["new"], where)
    elif op == "append_text":
        p.text += " " + change["text"]
    elif op == "set_point":
        if change["point"] not in p.points:
            raise ValueError(f"{where}: no point {change['point']}")
        p.points[change["point"]] = change["text"]
    elif op == "insert_point":
        at, shifted = int(change["point"]), {}
        for label, text in p.points.items():
            shifted[str(int(label) + (int(label) >= at))] = text
        shifted[str(at)] = change["text"]
        p.points = dict(sorted(shifted.items(), key=lambda kv: int(kv[0])))
    else:
        raise ValueError(f"unknown operation {op}")


def build() -> list[Version]:
    sources = {s["id"]: s for s in yaml.safe_load((DATA / "sources.yaml").read_text("utf-8"))}
    base = next(iter(sources.values()))
    history: dict[str, list[Version]] = {
        a.number: [Version(a, base["in_force"], None, base["id"])]
        for a in parse_law(read_lines(DATA / "raw" / base["file"]))
    }

    def new_version(number: str, day: date, source: str) -> Version:
        """The version to edit: one per article per act, even with several changes."""
        current = history[number][-1]
        if current.valid_to is not None:
            raise ValueError(f"član {number} is no longer in force")
        if current.source == source and current.valid_from == day:
            return current
        current.valid_to, current.ended_by = day, source
        history[number].append(Version(copy.deepcopy(current.article), day, None, source))
        return history[number][-1]

    for act in yaml.safe_load((DATA / "amendments.yaml").read_text("utf-8")):
        source = act["source"]
        day = act.get("date", sources[source]["in_force"])
        for change in act["changes"]:
            if change["op"] == "end":
                for number in article_range(change["articles"]):
                    current = history[number][-1]
                    if current.valid_to is not None:
                        raise ValueError(f"član {number} already ended")
                    current.valid_to, current.ended_by = day, source
            elif change["op"] == "set_article":
                number = change["article"]
                article = parse_quoted_article(read_lines(DATA / "raw" / sources[source]["file"]), number)
                if number in history:
                    version = new_version(number, day, source)
                    article.chapter = version.article.chapter
                    version.article = article
                else:
                    article.chapter = history[change["after"]][-1].article.chapter
                    history[number] = [Version(article, day, None, source)]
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


def law_on(versions: list[Version], day: date) -> dict[str, Version]:
    return {v.article.number: v for v in versions if v.applies_on(day)}
