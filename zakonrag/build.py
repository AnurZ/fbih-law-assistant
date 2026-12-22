"""python -m zakonrag.build  ->  data/processed/provisions.jsonl (one row per stav)"""
import json

from .versions import DATA, build


def rows(versions):
    for v in versions:
        a = v.article
        for p in a.paragraphs:
            stav = f" stav {p.number}." if p.number else ""
            yield {
                "id": f"{a.number}-{p.number or 0}@{v.valid_from}",
                "citation": f"Zakon o radu FBiH, član {a.number}.{stav}",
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
    versions = build()
    out = DATA / "processed" / "provisions.jsonl"
    out.parent.mkdir(exist_ok=True)
    data = list(rows(versions))
    with out.open("w", encoding="utf-8", newline="\n") as f:
        for row in data:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    current = sum(v.valid_to is None for v in versions)
    print(f"{len(versions)} article versions ({current} in force), {len(data)} rows -> {out.name}")


if __name__ == "__main__":
    main()
