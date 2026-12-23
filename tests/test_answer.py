from datetime import date

import pytest

from zakonrag import llm as llm_module
from zakonrag.answer import answer, build_prompt, without_needless_yes
from zakonrag.llm import LLMError, _parse
from zakonrag.search import Hit

DAY = date(2026, 12, 22)
HIT = Hit("ZR 21(2)", "ZR", "Zakon o radu FBiH", "21", "Probni rad", "Zakon o radu FBiH. Probni rad",
          "Najduže šest mjeseci.", date(2016, 4, 14), None, False, "26/16", None, 0.9)


class FakeSearch:
    def __init__(self, hits):
        self.hits = hits

    def __call__(self, *args):
        return self.hits

    def whole_articles(self, hits, day):
        return hits

    def only(self, laws):
        return FakeSearch([h for h in self.hits if h.law in laws])


def run(reply=None, score=0.9, error=None, hits=None, **kwargs):
    HIT.score = score

    def model(system, prompt):
        if error:
            raise error
        return reply
    found = [HIT] if hits is None else hits
    return answer("Koliko traje probni rad?", DAY, FakeSearch(found), kwargs.get("llm", model), min_score=0.1)


def reply(answerable=True, text="Šest mjeseci.", citations=("ZR 21(2)",)):
    return {"answerable": answerable, "answer": text, "citations": list(citations)}


def test_good_answer_keeps_its_source():
    a = run(reply())
    assert (a.status, a.text, a.citations) == ("answered", "Šest mjeseci.", [HIT])


@pytest.mark.parametrize("citations", [["ZR 999(1)"], ["ZR 21(2)", "ZR 999(1)"], ["21(2)"], []])
def test_an_answer_with_a_bad_citation_is_thrown_away(citations):
    a = run(reply(citations=citations))
    assert (a.status, a.text, a.citations, a.related) == ("rejected", "", [], [HIT])


@pytest.mark.parametrize("bad", [reply(answerable=False), reply(text="  ")])
def test_the_model_can_refuse(bad):
    assert run(bad).status == "refused"


def test_low_score_refuses_without_asking_the_model():
    assert run(error=AssertionError("must not be called"), score=0.05).status == "refused"
    assert run(error=AssertionError("must not be called"), hits=[]).status == "refused"


def test_when_the_model_is_down_the_articles_are_still_shown():
    a = run(error=LLMError("limit"))
    assert (a.status, a.related, a.problem) == ("sources_only", [HIT], "limit")
    assert run(llm=None).status == "sources_only"


@pytest.mark.parametrize("question, refused", [
    ("Koliko godišnjeg imaju radnici u Republici Srpskoj?", True),
    ("Koliki je otkazni rok u RS?", True),
    ("Radim u Brčkom, koliko traje probni rad?", True),
    ("Koliko traje probni rad u Federaciji?", False),
    ("Prsa me bole, moram li raditi?", False),
])
def test_other_entities_are_refused_before_the_model(question, refused):
    a = answer(question, DAY, FakeSearch([HIT]), lambda s, p: reply(), min_score=0)
    assert (a.status == "refused") == refused


def test_the_state_consumer_law_also_answers_for_other_entities():
    hit = Hit("ZZP 47(1)", "ZZP", "", "47", "", "", "15 dana.", DAY, None, False, "25/06", None, 0.9)
    a = answer("Živim u RS. Mogu li vratiti robu?", DAY, FakeSearch([HIT, hit]),
               lambda s, p: reply(citations=["ZZP 47(1)"]), min_score=0)
    assert (a.status, a.citations, a.related) == ("answered", [hit], [])


def test_markers_in_the_text_become_words():
    a = run(reply(text="Šest mjeseci [ZR 21(2)]. Kazna [PIO 171(1) t. b]."))
    assert a.text == "Šest mjeseci (član 21. stav 2.). Kazna (član 171. stav 1. tačka b.)."


def test_prompt_contains_the_law_the_date_and_the_question():
    prompt = build_prompt("Pitanje?", DAY, [HIT])
    assert "[ZR 21(2)]" in prompt and "22.12.2026." in prompt and "<pitanje>Pitanje?</pitanje>" in prompt


@pytest.mark.parametrize("text", ["not json", "{}", "[]", '{"answerable": true, "answer": "x", "citations": null}'])
def test_broken_model_replies_are_errors(text):
    with pytest.raises(LLMError):
        _parse(lambda: text)


@pytest.mark.parametrize("statuses, works", [([503, 200], True), ([503, 503, 503], False), ([429], False)])
def test_overloaded_model_is_asked_again(monkeypatch, statuses, works):
    left = list(statuses)

    class Response:
        def __init__(self):
            self.status_code = left.pop(0)

        def json(self):
            return {"ok": True}

    monkeypatch.setattr(llm_module.httpx, "post", lambda *a, **kw: Response())
    monkeypatch.setattr(llm_module.time, "sleep", lambda s: None)
    if works:
        assert llm_module._post("u", {}, {}) == {"ok": True}
    else:
        with pytest.raises(LLMError):
            llm_module._post("u", {}, {})
    assert left == []


def test_gemini_request_and_reply(monkeypatch):
    sent = {}

    class Response:
        status_code = 200

        def json(self):
            return {"candidates": [{"content": {"parts": [
                {"text": '{"answerable": true, "answer": "Da.", "citations": ["ZR 21(2)"]}'}]}}]}

    monkeypatch.setattr(llm_module.httpx, "post", lambda url, **kw: sent.update(url=url, **kw) or Response())
    monkeypatch.setattr(llm_module.config, "LLM_API_KEY", "secret")
    assert llm_module.ask_gemini("s", "p")["citations"] == ["ZR 21(2)"]
    assert "secret" not in sent["url"] and sent["headers"]["x-goog-api-key"] == "secret"


@pytest.mark.parametrize("question, text, expected", [
    ("Koliko dana ranije moram javiti?", "Da, morate javiti ranije.", "Morate javiti ranije."),
    ("Moram li javiti?", "Da, morate.", "Da, morate."),
    ("Koliko godina treba?", "Da biste mogli, treba 25.", "Da biste mogli, treba 25.")])
def test_yes_is_only_kept_for_yes_no_questions(question, text, expected):
    assert without_needless_yes(question, text) == expected
