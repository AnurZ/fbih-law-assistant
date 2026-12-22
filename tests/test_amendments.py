"""Everything typed into amendments.yaml must appear in the official PDF."""
import re

import yaml

from zakonrag.pdf_text import join_lines, read_lines
from zakonrag.versions import DATA


def squash(text):
    return re.sub(r"[\W_]+", "", text).lower()


def test_typed_text_matches_the_official_pdf():
    files = {s["id"]: s.get("file") for s in yaml.safe_load((DATA / "sources.yaml").read_text("utf-8"))}
    checked = 0
    for act in yaml.safe_load((DATA / "amendments.yaml").read_text("utf-8")):
        for c in act["changes"]:
            if c["op"] in ("end", "note", "set_article"):
                continue
            pdf = squash(join_lines(read_lines(DATA / "raw" / files[act["source"]])))
            for part in [c.get("check") or c.get("new") or c["text"], *c.get("points", {}).values()]:
                assert squash(part) in pdf, (act["source"], c["article"], part)
                checked += 1
    assert checked >= 20
