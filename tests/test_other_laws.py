"""The laws added after Zakon o radu, checked against what the gazettes say."""
import re
from datetime import date

import pytest

from zakonrag.versions import build, law_on, laws

TODAY = date(2026, 12, 22)


def text(law, number, stav=None, day=TODAY):
    return law_on(build(law), day)[number].article.paragraph(stav).full_text()


@pytest.mark.parametrize("law, start, last", [
    ("ZNR", date(2020, 11, 7), 93), ("ZS", date(2016, 4, 14), 16), ("MRS", date(2021, 7, 1), 34),
    ("REP", date(2021, 12, 30), 36), ("PIO", date(2018, 3, 1), 153), ("ZZP", date(2006, 4, 12), 131)])
def test_no_article_is_missing(law, start, last):
    assert list(law_on(build(law), start)) == [str(n) for n in range(1, last + 1)]
    assert law_on(build(law), date.fromordinal(start.toordinal() - 1)) == {}


@pytest.mark.parametrize("law", [i for i in laws() if i != "ZR"])
def test_stavovi_are_in_order_and_clean(law):
    for v in build(law):
        numbers = [p.number for p in v.article.paragraphs]
        where = f"{law} {v.article.number}"
        assert numbers == [None] or numbers == list(range(1, len(numbers) + 1)), where
        for p in v.article.paragraphs:
            assert p.text, where
            assert not re.search(r"Član \d+\w?\.$|[{}~|^]|\ufffe", p.full_text()), where


@pytest.mark.parametrize("day, words", [
    (date(2021, 11, 17), "62 godine života"), (date(2021, 11, 18), "58 godina života")])
def test_pension_article_144_changes_on_the_right_day(day, words):
    assert words in text("PIO", "144", day=day)


def test_pensions_are_adjusted_twice_a_year_since_2026():
    assert "15. aprila" in text("PIO", "79", 1, date(2025, 12, 31))
    assert "1. januara i 1. jula" in text("PIO", "79", 1, date(2026, 1, 1))


def test_swiss_franc_ban_did_not_exist_before_2015():
    assert "52a" not in law_on(build("ZZP"), date(2015, 11, 24))
    assert "osim u eurima" in text("ZZP", "52a", day=date(2015, 11, 25))


def test_old_gazette_letters_and_split_words_are_repaired():
    assert "potrošač" in text("ZZP", "47", 1)
    whole = " ".join(p.full_text() for v in build("ZZP") for p in v.article.paragraphs)
    assert not re.search(r"or gan|pe riod|au tom|stu pa|\w - ?\n", whole)
