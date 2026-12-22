"""Split the law into articles (član), paragraphs (stav) and points (tačka)."""
import re
from dataclasses import dataclass, field

from .pdf_text import join_lines

ARTICLE = re.compile(r"^Član (\d+[a-z]?)\.?$")
CHAPTER = re.compile(r"^[IVX]+\s*[-–]\s*\S")
PARAGRAPH = re.compile(r"^\((\d+)\)\s*(.*)$")
POINT = re.compile(r"^([a-z]|\d{1,3})[.)]\s*(.*)$")


@dataclass
class Paragraph:
    number: int | None          # None when the article has no numbered stav
    text: str
    points: dict[str, str] = field(default_factory=dict)

    def full_text(self) -> str:
        return "\n".join([self.text] + [f"{k}. {v}" for k, v in self.points.items()])


@dataclass
class Article:
    number: str
    title: str
    chapter: str
    paragraphs: list[Paragraph]

    def paragraph(self, number: int | None) -> Paragraph:
        return next(p for p in self.paragraphs if p.number == number)


def next_label(label: str | None, first: str) -> bool:
    """Is `first` the point we expect after `label`? Points must be in order,
    otherwise a wrapped line such as '157. stav 1.)' would look like a point."""
    if label is None:
        return first in ("a", "1")
    if label.isdigit():
        return first == str(int(label) + 1)
    return first == chr(ord(label) + 1)


def parse_body(lines: list[str]) -> list[Paragraph]:
    paragraphs: list[Paragraph] = []
    buffer: list[str] = []
    number: int | None = None
    points: dict[str, list[str]] = {}
    label: str | None = None

    def flush():
        if buffer or points:
            paragraphs.append(Paragraph(number, join_lines(buffer),
                                        {k: join_lines(v) for k, v in points.items()}))

    for line in lines:
        if m := PARAGRAPH.match(line):
            flush()
            number, buffer, points, label = int(m[1]), [m[2]], {}, None
        elif (m := POINT.match(line)) and next_label(label, m[1]):
            label = m[1]
            points[label] = [m[2]] if m[2] else []
        elif label:
            points[label].append(line)
        else:
            buffer.append(line)
    flush()
    return paragraphs


def split_heading(lines: list[str]) -> tuple[list[str], str | None, str]:
    """`lines` is everything between two 'Član N.' lines. The end of it can hold
    the next article's chapter and title. Returns (body, chapter, title)."""
    start = len(lines)
    while start > 0 and not re.search(r"[.;:,]$", lines[start - 1]):
        start -= 1
    tail = lines[start:]
    if not tail:
        return lines, None, ""

    # The title starts at the last line that begins with a capital letter;
    # lines after it are the wrapped rest of the title.
    t = max((i for i, line in enumerate(tail) if line[0].isupper()), default=None)
    if t is None:
        return lines, None, ""
    c = next((i for i, line in enumerate(tail) if CHAPTER.match(line)), None)
    if c is None:
        return lines[:start + t], None, join_lines(tail[t:])
    if c == t:
        return lines[:start + c], join_lines(tail[c:]), ""
    return lines[:start + c], join_lines(tail[c:t]), join_lines(tail[t:])


def parse_law(lines: list[str]) -> list[Article]:
    heads = [i for i, line in enumerate(lines) if ARTICLE.match(line)]
    articles = []
    _, chapter, title = split_heading(lines[:heads[0]])
    for pos, i in enumerate(heads):
        last = pos == len(heads) - 1
        block = lines[i + 1: None if last else heads[pos + 1]]
        if last:  # cut the signatures
            cut = next((k for k, x in enumerate(block) if x.startswith("PREDSJEDAVAJU")), len(block))
            body, new_chapter, new_title = block[:cut], None, ""
        else:
            body, new_chapter, new_title = split_heading(block)
        articles.append(Article(ARTICLE.match(lines[i])[1], title, chapter or "", parse_body(body)))
        chapter, title = new_chapter or chapter, new_title
    return articles


def parse_quoted_article(lines: list[str], number: str) -> Article:
    """Take a whole new article out of an amending act: „Član 20a. ... “"""
    start = next(i for i, x in enumerate(lines) if re.match(rf"^[„\"]Član {number}\.$", x))
    end = next(i for i in range(start, len(lines)) if re.search(r"[“”]\.?$", lines[i]))
    block = lines[start + 1:end] + [re.sub(r"[“”]\.?$", "", lines[end])]
    first = next(i for i, x in enumerate(block) if PARAGRAPH.match(x))
    return Article(number, join_lines(block[:first]), "", parse_body(block[first:]))
