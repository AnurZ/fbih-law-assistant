"""Everything typed into the amendments.yaml files must appear in the official PDF."""
import re

import pytest

from zakonrag.pdf_text import join_lines, read_lines
from zakonrag.versions import DATA, laws


def squash(text):
    return re.sub(r"[\W_]+", "", text).lower()


def typed(change):
    """The pieces of text a person typed for this change."""
    if change["op"] in ("end", "note", "move_paragraph", "delete_paragraph"):
        return []
    main = change.get("check") or change.get("new") or change.get("text") or change.get("title")
    return ([main] if main else []) + list(change.get("points", {}).values())


@pytest.mark.parametrize("law_id, expected", [("ZR", 20), ("PIO", 25), ("ZZP", 2)])
def test_typed_text_matches_the_official_pdf(law_id, expected):
    law = laws()[law_id]
    files = {s["id"]: s.get("file") for s in law.read("sources")}
    checked = 0
    for act in law.read("amendments"):
        if not files.get(act["source"]):
            continue
        pdf = squash(join_lines(read_lines(DATA / law_id / "raw" / files[act["source"]], dict(law.repairs))))
        for change in act["changes"]:
            for part in typed(change):
                assert squash(part) in pdf, (act["source"], change["article"], part)
                checked += 1
    assert checked >= expected
