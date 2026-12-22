"""python -m zakonrag.build  ->  data/provisions.jsonl (one row per stav, for reading and checking)"""
import json

from .versions import DATA, build_all


def rows(versions):
    for v in versions:
        a = v.article
        for p in a.paragraphs:
            stav = f" stav {p.number}." if p.number else ""
            yield {
                "id": f"{v.law.id} {a.number}-{p.number or 0}@{v.valid_from}",
                "citation": f"{v.law.name}, član {a.number}.{stav}",
                "law": v.law.id,
                "article": a.number,
                "paragraph": p.number,
                "title": a.title,
                "chapter": a.chapter,
                "text": p.full_text(),
                "valid_from": str(v.valid_from),
                "valid_to": str(v.valid_to) if v.valid_to else None,
                "source": v.source,
                "ended_by": v.ended_by,
                "note": v.note,
            }


def main():
    versions = build_all()
    data = list(rows(versions))
    with (DATA / "provisions.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for row in data:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    for law in dict.fromkeys(v.law for v in versions):
        mine = [v for v in versions if v.law is law]
        print(f"{law.id:4} {sum(v.valid_to is None for v in mine):4} articles in force, {len(mine):4} versions")
    print(f"{len(data)} rows -> provisions.jsonl")


if __name__ == "__main__":
    main()
