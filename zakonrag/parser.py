"""Split a law into articles (član), paragraphs (stav) and points (tačka)."""
import re
from dataclasses import dataclass, field

from .pdf_text import join_lines

ARTICLE = re.compile(r"^Član (\d+[a-z]?)\*?\.?$")
CHAPTER = re.compile(
    r"^(?:[IVX]+\s*[-–.]\s*[A-ZČĆŽŠĐ]|DIO\s+\w+\s*[-–]|POGLAVLJE\s|\w+ DIO$|[A-D]\. [A-ZČĆŽŠĐ]{3})")
PARAGRAPH = re.compile(r"^\((\d+)\)\s*(.*)$")
POINT = re.compile(r"^(dž|lj|nj|[a-zčćđšž]|\d{1,3})[.)]\s*(.*)$")
GROUP_NUMBER = re.compile(r"^(?:\d+\.|[a-z]\)|[A-D]\.)\s*(?=[A-ZČĆŽŠĐ])")

# Lists go a, b, c... but laws often skip these letters.
LETTERS = "a b c č ć d dž đ e f g h i j k l lj m n nj o p q r s š t u v w x y z ž".split()
OPTIONAL = set("č ć dž đ lj nj q š w x y ž".split())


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


def is_next_stav(number: int | None, m: re.Match) -> bool:
    """A wrapped line can start with '(1) ovog člana' or '(2);'. A real stav has the next number
    and starts with a capital letter. (One law skips a number, so a gap of one is fine.)"""
    return 0 < int(m[1]) - (number or 0) <= 2 and re.match(r'[A-ZČĆŽŠĐ„"“\d]|$', m[2]) is not None


def next_label(label: str | None, first: str) -> bool:
    """Is `first` the point we expect after `label`? Points must be in order,
    otherwise a wrapped line such as '157. stav 1.)' would look like a point."""
    if label is None:
        return first in ("a", "1")
    if label.isdigit() or first.isdigit():
        return label.isdigit() and first.isdigit() and int(first) == int(label) + 1
    between = LETTERS[LETTERS.index(label) + 1:LETTERS.index(first)]
    return LETTERS.index(first) > LETTERS.index(label) and set(between) <= OPTIONAL


def parse_body(lines: list[str], unnumbered: bool = False) -> list[Paragraph]:
    """`unnumbered`: the law has no (1), (2), so every new sentence line starts a stav."""
    paragraphs: list[Paragraph] = []
    buffer: list[str] = []
    number: int | None = None
    points: dict[str, list[str]] = {}
    label: str | None = None

    def flush():
        if buffer or points:
            paragraphs.append(Paragraph(number, join_lines(buffer),
                                        {k: join_lines(v) for k, v in points.items()}))

    previous = ""
    for line in lines:
        if (m := PARAGRAPH.match(line)) and is_next_stav(number, m):
            flush()
            number, buffer, points, label = int(m[1]), [m[2]], {}, None
        elif (m := POINT.match(line)) and next_label(label, m[1]):
            label = m[1]
            points[label] = [m[2]] if m[2] else []
        elif unnumbered and previous.endswith(".") and line[0].isupper():
            flush()
            buffer, points, label = [line], {}, None
        elif label:
            points[label].append(line)
        else:
            buffer.append(line)
        previous = line
    flush()
    if unnumbered and len(paragraphs) > 1:
        for i, p in enumerate(paragraphs, start=1):
            p.number = i
    return paragraphs


def split_heading(lines: list[str], several: bool = False) -> tuple[list[str], list[str], str]:
    """`lines` is everything between two 'Član N.' lines. The end of it can hold
    the next article's chapter and title. Returns (body, chapters, title).
    `several`: a heading and a subheading can follow each other; the last one is the title."""
    start = len(lines)
    while start > 0 and not re.search(r"[.;:,\"”“)]$", lines[start - 1]):
        start -= 1
    tail = lines[start:]
    chapters, title = [], []
    # The title starts at the last line that begins with a capital letter (or "3. Capital");
    # lines after it are the wrapped rest of the title.
    starts = [i for i, line in enumerate(tail)
              if line[0].isupper() or CHAPTER.match(line) or GROUP_NUMBER.match(line)]
    if not starts:
        return lines, [], ""
    first_chapter = next((i for i, line in enumerate(tail) if CHAPTER.match(line)), None)
    if first_chapter is not None:
        begin = first_chapter
    else:
        begin = starts[0] if several else starts[-1]
    for line in tail[begin:]:
        if CHAPTER.match(line):
            chapters.append([line])
        elif chapters and not title and line.isupper():
            chapters[-1].append(line)       # a chapter name wrapped to the next line
        elif title and not (line[0].isupper() or GROUP_NUMBER.match(line)):
            title.append(line)
        else:
            title = [line]
    return lines[:start + begin], [join_lines(c) for c in chapters], join_lines(title)


def bracket_title(block: list[str]) -> tuple[str, list[str]]:
    """'(Title)' on the first lines of an article, but not a '(1)'."""
    if not block or not block[0].startswith("(") or PARAGRAPH.match(block[0]):
        return "", block
    end = next(i for i, line in enumerate(block) if line.endswith(")"))
    return join_lines(block[:end + 1])[1:-1], block[end + 1:]


def parse_law(lines: list[str], titles: str = "above", unnumbered: bool = False) -> list[Article]:
    heads = [i for i, line in enumerate(lines) if ARTICLE.match(line)]
    # A consolidated text can end with leftovers of the amending acts.
    stop = next((i for i, line in enumerate(lines) if line.startswith("Samostalni član")), len(lines))
    heads = [i for i in heads if i < stop]

    articles = []
    chapters: list[str] = []
    title = ""

    def heading(block: list[str]) -> list[str]:
        nonlocal chapters, title
        body, new_chapters, new_title = split_heading(block, several=titles == "group")
        if new_chapters:
            # "DIO DRUGI" starts over; "POGLAVLJE II" only replaces the previous poglavlje.
            keep = [c for c in chapters if "DIO" in c] if new_chapters[0].startswith("POGLAVLJE") else []
            chapters, title = keep + new_chapters, ""
        if titles == "above":
            title = new_title
        elif titles == "group" and new_title:
            title = GROUP_NUMBER.sub("", new_title)
        return body

    heading(lines[:heads[0]])
    for pos, i in enumerate(heads):
        number, chapter, own_title = ARTICLE.match(lines[i])[1], " / ".join(chapters), title
        if pos == len(heads) - 1:       # cut the signatures
            block = lines[i + 1:stop]
            cut = next((k for k, x in enumerate(block) if re.match(r"(PREDSJEDAVAJU|Predsjedavaju|PSBiH)", x)), len(block))
            body = block[:cut]
        else:
            body = heading(lines[i + 1:heads[pos + 1]])
        if titles == "brackets":
            own_title, body = bracket_title(body)
        articles.append(Article(number, own_title, chapter, parse_body(body, unnumbered)))
    return articles


def parse_quoted_article(lines: list[str], number: str) -> Article:
    """Take a whole new article out of an amending act: „Član 20a. ... “"""
    start = next(i for i, x in enumerate(lines) if re.match(rf"^[„\"“]Član {number}\.$", x))
    end = next(i for i in range(start, len(lines)) if re.search(r"[“”]\.?$", lines[i]))
    block = lines[start + 1:end] + [re.sub(r"[“”]\.?$", "", lines[end])]
    title, block = bracket_title(block)
    first = next(i for i, x in enumerate(block) if PARAGRAPH.match(x))
    return Article(number, title or join_lines(block[:first]), "", parse_body(block[first:]))
