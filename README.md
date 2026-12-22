# fbih-law-assistant

Ask a question about the Labour Law of the Federation of Bosnia and Herzegovina
(Zakon o radu FBiH) in everyday Bosnian. The answer cites the exact article,
**as the law stood on the date you choose**, and shows its text. If the law doesn't
cover the question, the app says so.

![The app answering a question about 2020](docs/screenshot.png)

*The page with a sample answer; the search result and the law text are real.*

*Not legal advice.*

## Why dates matter

The 2016 law was changed by five later acts, and many copies online are outdated.
In May 2020 the text said you had to complain to your employer before suing for
unpaid wages. Since June 2022 you don't have to. The app answers for both.

## Results

57 questions in everyday language, search only:

| Method | Right paragraph first | In top 6 |
|---|---|---|
| Keyword | 26% | 42% |
| Hybrid (keyword + vector) | 37% | 74% |
| Vector | 65% | 93% |
| **Vector + re-ranking** (used) | **79%** | **95%** |

The language model sees a right paragraph for 55 of the 57.

Full report: [evaluation/results.md](evaluation/results.md). What I learned from it:

- **Hybrid search was worse than vector search alone.** People write "plata" and "šef",
  the law says "plaća" and "poslodavac", so keyword results are weak and drag the good
  ones down. The app uses vector search plus re-ranking.
- **Search small, read big.** Search works on single paragraphs (stav), but the language
  model gets the whole article, so it also sees the exceptions.

The questions were written after reading the law, and the methods were compared on the
same questions, so expect lower numbers with real users.

Full answers with Gemini Flash-Lite, all 70 questions:

| Check | Result |
|---|---|
| Real questions answered with a right citation | **53 of 57** |
| Off-topic questions refused | **13 of 13** |

The four misses were refusals, not wrong answers. [evaluation/answer-results.md](evaluation/answer-results.md)
explains each one, and two answers that were right but weak.

## How it works

    2016 PDF + amendments  ->  every version of every article, with dates
                           ->  one vector per paragraph, in Postgres (pgvector)

    question + date  ->  10 closest paragraphs that applied that day  ->  re-ranked
                     ->  language model answers from the whole articles
                     ->  citations checked  ->  answer, or refusal

Questions about Republika Srpska or Brčko are refused by a rule in the code, because they have
their own laws. An answer is thrown away if it cites anything the model
wasn't given, and only the articles are shown. The law text on the
page comes from the database, never from the model. [docs/how-it-works.md](docs/how-it-works.md)
explains each part and the reasons behind it.

**Stack:** Python, FastAPI, PostgreSQL + pgvector, bge-m3 embeddings, bge-reranker-v2-m3,
Gemini (or any OpenAI-compatible model), Docker, GitHub Actions.

## Run it

You need Docker. Optional: a free Gemini key from [Google AI Studio](https://aistudio.google.com)
as `LLM_API_KEY` in `.env` (copy `.env.example`). Without a key the app shows the closest
articles but writes no answer. With one, the question and the articles are sent to Google.

    docker compose up          # then open http://localhost:8000

The first start downloads about 4.5 GB of search models. A question takes a few seconds
without a graphics card. On Windows you can double-click `start.bat` instead, which uses an
NVIDIA card if there is one.

To develop:

    docker compose up -d db
    pip install -r requirements.txt -r requirements-models.txt
    python -m zakonrag.index
    python -m uvicorn zakonrag.api:app
    python -m pytest                      # small stand-in models, runs in seconds
    python -m zakonrag.evaluate           # the search table
    python -m zakonrag.evaluate answers   # full answers, needs a model key

To see any article on any date: `python -m zakonrag.show 114 2020-05-01`

## Known limits

- The text comes from the parliament's PDFs, not from the printed Službene novine. They
  contain typos ("radnog njesta" in Article 25), which are kept. Article 175 has no
  paragraph numbers there, although other copies number them.
- The 2018 act misquotes the phrase it deletes from Article 42(4). The code deletes the
  phrase that is really in the law; see the comment in `data/amendments.yaml`.
- The Constitutional Court found the 2018 change to Article 114 unconstitutional in 2020
  (U-16/18), but the text was only changed in 2022. Those versions carry a note; the app
  does not decide which rule a court would have applied in between.
- Only this one law. Collective agreements, cantonal rules and Republika Srpska are not covered.
- Checked up to act 39/24. A new Labour Law was being prepared in 2026.
- A right citation doesn't guarantee a right explanation, so always read the article shown.
