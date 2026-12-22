from datetime import date

import pytest

from zakonrag.chunks import make_chunks, same_provision
from zakonrag.search import MODES, Hit, merge
from zakonrag.versions import build

TODAY = date(2026, 12, 22)


def hit(ref):
    return Hit(ref, ref, "", "", "", TODAY, None, "", None, 0.0)


@pytest.mark.parametrize("mode", MODES)
def test_every_method_finds_the_probation_limit(search, mode):
    assert "21(2)" in [h.ref for h in search("Koliko traje probni rad?", TODAY, mode)[:6]]


@pytest.mark.parametrize("mode", MODES)
def test_only_the_law_of_that_day_is_searched(search, mode):
    for day in (date(2016, 5, 1), date(2020, 5, 1), TODAY):
        hits = search("rad studenta, zahtjev poslodavcu, radna knjižica", day, mode, 30)
        assert hits
        assert all(h.valid_from <= day and (h.valid_to is None or day < h.valid_to) for h in hits)


def test_keyword_search_understands_word_endings(search):
    assert search("otpremninama", TODAY, "keyword", 1)[0].article == "111"


@pytest.mark.parametrize("question", ["", "???", "kada li će", "' OR 1=1 --", "a & b | !c", "%s {day}"])
def test_strange_questions_do_not_break_the_search(search, question):
    for mode in MODES:
        search(question, TODAY, mode)


def test_whole_articles_adds_the_missing_stav(search):
    hits = [h for h in search("zahtjev poslodavcu tužba sud", TODAY, "keyword", 30) if h.ref == "114(2)"]
    assert [h.ref for h in search.whole_articles(hits, TODAY)] == ["114(1)", "114(2)", "114(3)"]
    old = search.whole_articles(hits, date(2020, 5, 1))
    assert "otkaza ugovora" in old[2].text


def test_whole_articles_keeps_only_found_points_of_a_long_list(search):
    hits = [h for h in search("prekršaj plaća doprinosi rok", TODAY, "keyword", 100) if h.ref == "171(1) t. 53"]
    assert [h.ref for h in search.whole_articles(hits, TODAY)] == ["171(1) t. 53", "171(2)", "171(3)", "171(4)"]


def test_nothing_applied_before_the_law_existed(search):
    assert search("probni rad", date(2015, 1, 1), "rerank") == []


def test_untitled_articles_get_context():
    student = next(c for c in make_chunks(build()) if c.ref == "166a(5)")
    assert student.title == "" and "studentom" in student.search_text()


def test_merge_prefers_what_both_methods_found():
    assert [h.ref for h in merge([hit("a"), hit("b")], [hit("c"), hit("b")])][0] == "b"


def test_long_fine_list_is_split_into_points():
    fines = [c for c in make_chunks(build()) if c.article == "171" and c.valid_to is None]
    assert sum(c.ref.startswith("171(1) t. ") for c in fines) == 73
    assert same_provision("171(1) t. 53", "171(1)") and not same_provision("21(2)", "21(1)")


def test_every_reference_is_unique_on_any_day():
    for day in (date(2016, 5, 1), date(2019, 1, 1), TODAY):
        refs = [c.ref for c in make_chunks(build())
                if c.valid_from <= day and (c.valid_to is None or day < c.valid_to)]
        assert len(refs) == len(set(refs))
