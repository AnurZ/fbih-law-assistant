"""Every answer key must point at a provision that applied on that date."""
import re

from zakonrag.evaluate import load_questions
from zakonrag.versions import build, law_on


def test_accepted_provisions_exist_on_the_question_date():
    versions = build()
    for q in load_questions():
        law = law_on(versions, q["date"])
        for ref in q["articles"]:
            number, stav = re.fullmatch(r"(\d+[a-z]?)(?:\((\d+)\))?", ref).groups()
            numbers = [p.number for p in law[number].article.paragraphs]
            assert (int(stav) if stav else None) in numbers, (q["question"], ref)


def test_there_are_enough_questions_and_refusals():
    questions = load_questions()
    assert len({(q["question"], q["date"]) for q in questions}) == len(questions) >= 50
    assert sum(not q["articles"] for q in questions) >= 10
