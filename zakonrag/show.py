"""python -m zakonrag.show 114 [2020-05-01]  ->  print an article as it applied that day"""
import sys
from datetime import date

from .versions import build, law_on


def main():
    number = sys.argv[1]
    day = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date.today()
    version = law_on(build(), day).get(number)
    if version is None:
        sys.exit(f"Član {number}. nije na snazi na dan {day}.")
    a = version.article
    print(f"{a.chapter}\nČlan {a.number}. {a.title}")
    print(f"[{version.valid_from} – {version.valid_to or 'danas'}, Sl. novine FBiH {version.source}]\n")
    for p in a.paragraphs:
        print((f"({p.number}) " if p.number else "") + p.full_text())
    if version.note:
        print(f"\nNapomena: {version.note}")


if __name__ == "__main__":
    main()
