"""python -m zakonrag.show ZR 114 [2020-05-01]  ->  print an article as it applied that day"""
import sys
from datetime import date

from .versions import build, law_on, laws


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in laws():
        sys.exit("Usage: python -m zakonrag.show LAW ARTICLE [YYYY-MM-DD]\n"
                 + "\n".join(f"  {law.id:4} {law.name}" for law in laws().values()))
    law, number = sys.argv[1:3]
    day = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else date.today()
    version = law_on(build(law), day).get(number)
    if version is None:
        sys.exit(f"{laws()[law].name}: član {number}. nije na snazi na dan {day}.")
    a = version.article
    print(f"{version.law.name}\n{a.chapter}\nČlan {a.number}. {a.title}")
    start = "prije" if version.older else version.valid_from
    print(f"[{start} – {version.valid_to or 'danas'}, {version.source}]\n")
    for p in a.paragraphs:
        print((f"({p.number}) " if p.number else "") + p.full_text())
    if version.note:
        print(f"\nNapomena: {version.note}")


if __name__ == "__main__":
    main()
