# Zakon o radu FBiH – question answering with exact citations

Ask about the Labour Law of the Federation of Bosnia and Herzegovina and get an
answer that cites the exact article, **as the law stood on the date you ask about**.

> Work in progress. Done: phase 1, the versioned law. Not legal advice.

## Why versions matter

The 2016 law was changed by five later acts. Many copies online are outdated. Article 114 is
the best example: whether a worker *may* or *must* first complain to the employer
before going to court changed in 2018 and changed back in 2022.

    python -m zakonrag.show 114 2020-05-01    # "dužan je"
    python -m zakonrag.show 114               # "može"

## How it works

1. `data/sources.yaml` lists every act, its dates and its official PDF.
2. `zakonrag/parser.py` splits the 2016 PDF into član, stav and tačka.
3. `data/amendments.yaml` describes each change, and `zakonrag/versions.py` applies
   them in order. A change that doesn't fit the text stops the build.
4. `zakonrag/build.py` writes `data/processed/provisions.jsonl`, one row per stav
   with `valid_from` and `valid_to` (the first day it no longer applies).

## Run

    pip install -r requirements.txt
    python -m zakonrag.build
    python -m pytest

The PDFs are in `data/raw`. `python -m zakonrag.download` checks them and fetches missing ones.

## Known limits

- The text comes from the parliament's PDFs, not from the printed Službene novine.
  They contain typos (for example "radnog njesta" in Article 25), which are kept.
  Article 175 has no stav numbers there, although other copies number them.
- The 2018 act deletes a phrase from Article 42(4) but misquotes it. We delete the
  phrase that is really in the law; see the comment in `amendments.yaml`.
- The Constitutional Court found the 2018 change to Article 114 unconstitutional in
  2020 (U-16/18), but the text was only changed in 2022. Those versions carry a note;
  the code does not decide which rule a court would have applied in between.
- Articles 163-165 are treated as not applying from 30.06.2016.
- Checked up to act 39/24. A new Labour Law was being prepared in 2026.
