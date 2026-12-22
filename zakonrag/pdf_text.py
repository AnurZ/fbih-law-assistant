"""Read a law PDF and return its clean text lines."""
import re
from pathlib import Path

import pypdfium2


def read_lines(path: Path) -> list[str]:
    lines = []
    for page in pypdfium2.PdfDocument(path):
        text = page.get_textpage().get_text_range()
        lines += [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    # Drop empty lines and page numbers.
    return [line for line in lines if line and not re.fullmatch(r"\d{1,3}", line)]


def join_lines(lines: list[str]) -> str:
    """Undo line wrapping. 'Ekonomsko-' + 'socijalno' must not get a space."""
    text = ""
    for line in lines:
        if not text or re.search(r"\w-$", text):
            glue = ""
        else:
            glue = "\n" if line.startswith("- ") else " "   # keep dash lists as lists
        text += glue + line
    return text
