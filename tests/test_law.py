import re
from datetime import date

import pytest

from zakonrag.versions import build, law_on

VERSIONS = build("ZR")
TODAY = date(2026, 12, 22)


def article(number, day=TODAY):
    return law_on(VERSIONS, day)[number].article


def text(number, stav=None, day=TODAY):
    return article(number, day).paragraph(stav).full_text()


def test_original_law_has_all_184_articles():
    assert list(law_on(VERSIONS, date(2016, 4, 14))) == [str(n) for n in range(1, 185)]


def test_law_did_not_exist_before_it_came_into_force():
    assert law_on(VERSIONS, date(2016, 4, 13)) == {}


def test_versions_of_an_article_never_overlap():
    for a in {v.article.number for v in VERSIONS}:
        chain = [v for v in VERSIONS if v.article.number == a]
        for older, newer in zip(chain, chain[1:]):
            assert older.valid_from < older.valid_to == newer.valid_from


def test_stavovi_and_points_are_in_order_without_gaps():
    for v in VERSIONS:
        numbers = [p.number for p in v.article.paragraphs]
        assert numbers in ([None], list(range(1, len(numbers) + 1))), v.article.number
        for p in v.article.paragraphs:
            labels = list(p.points)
            if labels and labels[0].isdigit():
                assert labels == [str(i + 1) for i in range(len(labels))]
            else:
                assert labels == [chr(ord("a") + i) for i in range(len(labels))]


def test_no_heading_or_empty_text_leaked_into_a_stav():
    for v in VERSIONS:
        for p in v.article.paragraphs:
            assert p.text
            assert not re.search(r"Član \d+\w?\.$|[IVX]{2,} ?[-–] ?[A-ZČĆŽŠĐ]{4}", p.full_text())


@pytest.mark.parametrize("day, word", [
    (date(2018, 11, 16), "može u roku"),
    (date(2018, 11, 17), "dužan je u roku"),
    (date(2022, 6, 8), "dužan je u roku"),
    (date(2022, 6, 9), "može u roku"),
])
def test_article_114_changes_on_the_right_day(day, word):
    assert word in text("114", 1, day)


def test_2022_restored_article_114_exactly():
    assert article("114").paragraphs == article("114", date(2016, 5, 1)).paragraphs


@pytest.mark.parametrize("number, last_day", [
    ("163", date(2016, 6, 29)), ("172", date(2018, 11, 16)),
    ("150", date(2021, 6, 30)), ("136", date(2021, 12, 29)),
])
def test_articles_that_ended(number, last_day):
    assert number in law_on(VERSIONS, last_day)
    assert number not in law_on(VERSIONS, date.fromordinal(last_day.toordinal() + 1))


def test_student_contracts_exist_only_since_june_2024():
    assert "166a" not in law_on(VERSIONS, date(2024, 6, 5))
    assert "180 dana" in text("166a", 3, date(2024, 6, 6))


def test_fines_list_was_renumbered_twice():
    def points(day):
        return article("171", day).paragraph(1).points
    assert [len(points(date(y, 12, 1))) for y in (2016, 2018, 2024)] == [71, 72, 73]
    assert "ne isplati plaću" in points(TODAY)["53"]
    assert "166a" in points(TODAY)["72"]
