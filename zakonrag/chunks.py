"""Turn the laws into the pieces we search: one per stav.

The one exception is a stav with a very long list. The fines in Zakon o radu, član 171.
have 73 points on different subjects, so each point becomes its own piece."""
from dataclasses import dataclass
from datetime import date

from .versions import Version

LONG_LIST = 20


@dataclass
class Chunk:
    ref: str                    # "ZR 38(1)" or "ZR 171(1) t. 53", the id used in citations
    law: str                    # ZR
    law_name: str
    article: str
    title: str
    context: str                # what the text is about, when it doesn't say so itself
    text: str
    valid_from: date
    valid_to: date | None
    older: bool                 # the law applied before valid_from too, the app just starts there
    source: str
    note: str | None

    def search_text(self) -> str:
        """What the search models read."""
        return f"{self.context}\n{self.text}"


def make_chunks(versions: list[Version]) -> list[Chunk]:
    chunks = []
    for v in versions:
        a, law = v.article, v.law
        for p in a.paragraphs:
            ref = f"{law.id} {a.number}" + (f"({p.number})" if p.number else "")
            if len(p.points) > LONG_LIST:
                parts = [(f"{ref} t. {label}", f"{p.text} {label}. {text}")
                         for label, text in p.points.items()]
            else:
                parts = [(ref, p.full_text())]
            # Without a title we use the first stav: "Ne može biti mlađe od 18" is only
            # clear next to stav 1, which says the article is about students.
            about = a.title or (a.paragraphs[0].text if p is not a.paragraphs[0] else a.chapter)
            context = f"{law.name}. {about}" if about else law.name
            chunks += [Chunk(r, law.id, law.name, a.number, a.title, context, t, v.valid_from, v.valid_to,
                             v.older, v.source, v.note) for r, t in parts]
    return chunks


def same_provision(ref: str, accepted: str) -> bool:
    """'ZR 171(1) t. 53' and 'ZR 171(1)' both match the accepted answer 'ZR 171(1)'."""
    return ref.split(" t. ")[0] == accepted
