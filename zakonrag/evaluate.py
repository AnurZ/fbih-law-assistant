"""python -m zakonrag.evaluate          compare the search methods
python -m zakonrag.evaluate answers  also test full answers (needs a language model)"""
import json
import sys
import time

import psycopg
import yaml

from .answer import answer, search_for
from .chunks import same_provision
from .config import CONTEXT_SIZE, DATABASE_URL, MIN_SCORE, ROOT
from .search import MODES, Search
from .versions import laws

FOLDER = ROOT / "evaluation"


def load_questions() -> list[dict]:
    return yaml.safe_load((FOLDER / "questions.yaml").read_text("utf-8"))


def position(hits, accepted: list[str]) -> int | None:
    """Where the first accepted provision is in the results, counting from 1."""
    return next((i for i, h in enumerate(hits, 1)
                 if any(same_provision(h.ref, a) for a in accepted)), None)


def summary(positions: list[int | None]) -> dict:
    n = len(positions)
    return {"first": sum(p == 1 for p in positions) / n,
            "top3": sum(p is not None and p <= 3 for p in positions) / n,
            "top6": sum(p is not None and p <= 6 for p in positions) / n,
            "mrr": sum(1 / p for p in positions if p) / n}


def refusal_rates(rows: list[tuple[bool, float]], threshold: float) -> tuple[float, float]:
    """(share of off-topic questions refused, share of real questions wrongly refused)"""
    off = [s < threshold for ok, s in rows if not ok]
    real = [s < threshold for ok, s in rows if ok]
    return sum(off) / len(off), sum(real) / len(real)


def pick_threshold(rows: list[tuple[bool, float]]) -> float:
    """Half of the lowest score a real question got. Careful on purpose: the language model
    is a second filter, so losing a good question here is the worse mistake."""
    return min(s for ok, s in rows if ok) / 2


def evaluate_search(search) -> str:
    questions = load_questions()
    answerable = [q for q in questions if q["articles"]]
    lines = ["| Method | Right provision first | In top 3 | In top 6 | MRR | Time per question |",
             "|---|---|---|---|---|---|"]
    misses, scores, reads, per_law = [], {"dev": [], "test": []}, 0, []
    for mode in MODES:
        search("probni rad", questions[0]["date"], mode)        # load the models first
        start = time.perf_counter()
        found = [search_for(q["question"], search)(q["question"], q["date"], mode, 10) for q in questions]
        ms = (time.perf_counter() - start) / len(questions) * 1000
        results = [hits for hits, q in zip(found, questions) if q["articles"]]
        positions = [position(hits, q["articles"]) for hits, q in zip(results, answerable)]
        s = summary(positions)
        lines.append(f"| {mode} | {s['first']:.0%} | {s['top3']:.0%} | {s['top6']:.0%} | {s['mrr']:.2f} | {ms:.0f} ms |")
        if mode == "rerank":
            for law in laws().values():
                mine = [p for p, q in zip(positions, answerable) if q["articles"][0].split()[0] == law.id]
                s = summary(mine)
                per_law.append(f"| {law.name} | {len(mine)} | {s['first'] * len(mine):.0f} | {s['top6'] * len(mine):.0f} |")
            misses = [f"- {q['question']} ({q['date']}): expected {', '.join(q['articles'])}, "
                      f"first result {hits[0].ref if hits else 'none'}, right one {'at ' + str(p) if p else 'not in the first 10'}"
                      for q, hits, p in zip(answerable, results, positions) if p != 1]
            for q, hits in zip(answerable, results):
                provisions = search.whole_articles(hits[:CONTEXT_SIZE], q["date"])
                reads += position(provisions, q["articles"]) is not None
            for q, hits in zip(questions, found):
                scores[q["split"]].append((bool(q["articles"]), hits[0].score if hits else 0.0))

    suggested = pick_threshold(scores["dev"])
    off, real = refusal_rates(scores["test"], MIN_SCORE)
    return "\n".join([
        f"{len(answerable)} answerable questions, {len(questions) - len(answerable)} that must be refused.",
        f"With {len(answerable)} questions, one question is about {1 / len(answerable):.0%}, so small differences mean little.", "",
        *lines, "",
        f"The language model gets the whole articles of the first {CONTEXT_SIZE} results, not only the stav "
        f"that was found. That way it sees a right provision for {reads} of {len(answerable)} questions.", "",
        "## The best method, law by law", "",
        "| Law | Questions | Right provision first | In top 6 |", "|---|---|---|---|", *per_law, "",
        "## Refusing by score", "",
        f"Threshold in use: {MIN_SCORE} (suggested by the dev half: {suggested:.4f}).",
        f"On the test half it stops {off:.0%} of off-topic questions before the language model "
        f"and wrongly stops {real:.0%} of real ones. The model has to catch the rest.", "",
        "## Where the best method was not first", "", *misses, ""])


def evaluate_answers(search, llm, pause: float) -> str:
    rows = []
    for q in load_questions():
        result = answer(q["question"], q["date"], search, llm)
        if result.status == "sources_only":
            raise SystemExit(f"Stopped: {result.problem}")
        cited = [h.ref for h in result.citations]
        rows.append({"question": q["question"], "date": str(q["date"]), "expected": q["answer"],
                     "expected_articles": q["articles"], "status": result.status,
                     "answer": result.text, "cited": cited,
                     "right_citation": any(same_provision(c, a) for c in cited for a in q["articles"])})
        print(".", end="", flush=True)
        time.sleep(pause)
    print()
    (FOLDER / "answers.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), "utf-8")
    real = [r for r in rows if r["expected_articles"]]
    off = [r for r in rows if not r["expected_articles"]]
    return "\n".join([
        "| Check | Result |", "|---|---|",
        f"| Real questions answered with a right citation | {sum(r['right_citation'] for r in real)} of {len(real)} |",
        f"| Real questions wrongly refused | {sum(r['status'] == 'refused' for r in real)} of {len(real)} |",
        f"| Answers thrown away for a bad citation | {sum(r['status'] == 'rejected' for r in rows)} of {len(rows)} |",
        f"| Off-topic questions refused | {sum(r['status'] == 'refused' for r in off)} of {len(off)} |", "",
        "A right citation does not prove the wording is right. Read `answers.json`, where each",
        "answer is next to the expected one.", ""])


def main():
    from . import config
    from .llm import get_llm
    from .models import embed, rerank_scores
    with psycopg.connect(DATABASE_URL) as conn:
        search = Search(conn, embed, rerank_scores)
        if "answers" in sys.argv[1:]:
            llm = get_llm() or sys.exit("Set LLM_API_KEY in .env first.")
            report = f"# Answer results ({config.LLM_MODEL})\n\n" + evaluate_answers(search, llm, pause=6)
            name = "answer-results.md"
        else:
            report, name = "# Search results\n\n" + evaluate_search(search), "results.md"
    (FOLDER / name).write_text(report, "utf-8")
    print(report)


if __name__ == "__main__":
    main()
