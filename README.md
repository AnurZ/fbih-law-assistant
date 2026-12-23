# fbih-law-assistant

Ask a question about work, pensions, family or consumer rights in the Federation of Bosnia
and Herzegovina, in everyday Bosnian. The answer cites the exact article of
today's law, or **of the law on an earlier date you choose**, and shows its text. If the laws
don't cover the question, the app says so.

Here is a demo video:

![Demo: a question about being fired, the pension law today and in 2024, and a question the app refuses](docs/demo.gif)

The answers in the demo are real ones from Gemini, replayed with the waiting time shortened.

![The start page with four topics](docs/screenshot.png)

![An answer, with the parts of the law it used marked in yellow](docs/screenshot-answer.png)

*Not legal advice.*

## Why dates matter

Laws change, and many copies online are outdated. The 2016 Labour Law was changed by five
later acts. In May 2020 the text said you had to complain to your employer before suing for
unpaid wages. Since June 2022 you don't have to. The app answers for both.

## The laws

| Law | Applies from | Changes included |
|---|---|---|
| Zakon o radu FBiH (labour) | 2016 | five acts, up to 39/24 |
| Zakon o zaštiti na radu FBiH (safety at work) | 2020 | none found |
| Zakon o štrajku FBiH (strikes) | 2000 | none found |
| Zakon o mirnom rješavanju radnih sporova FBiH (labour disputes) | 2021 | none found |
| Zakon o reprezentativnosti sindikata i udruženja poslodavaca FBiH (unions) | 2021 | none found |
| Zakon o penzijskom i invalidskom osiguranju FBiH (pensions) | 2018 | five acts, up to 6/26 |
| Porodični zakon FBiH (family) | 2005 | official combined text, up to 32/19 |
| Zakon o zaštiti potrošača BiH (consumers) | 2006 | 88/15 |

The app uses today's law. For something that happened earlier, you can open "Desilo se ranije?" and
choose a date back to 14 April 2016, when the Labour Law came into force.

## Results

97 questions in everyday language, search only:

| Method | Right paragraph first | In top 6 |
|---|---|---|
| Keyword | 16% | 31% |
| Hybrid (keyword + vector) | 29% | 68% |
| Vector | 62% | 92% |
| **Vector + re-ranking** (used) | **71%** | **93%** |

The language model sees a right paragraph for 93 of the 97.

Full report: [evaluation/results.md](evaluation/results.md). What I learned from it:

- **Going from one law to eight didn't hurt the first one.** For the 57 questions I had then,
  the right paragraph is still first 45 times.
- **The consumer law is the weakest.** Its articles have no titles and one topic is spread over
  many short paragraphs, so the right one is first for only 3 of 8 questions.
- **Hybrid search was worse than vector search alone.** People write "plata" and "šef",
  the law says "plaća" and "poslodavac", so keyword results are weak and drag the good
  ones down. The app uses vector search plus re-ranking.
- **Search small, read big.** Search works on single paragraphs (stav), but the language
  model gets the whole article, so it also sees the exceptions.

The questions were written after reading the laws, and the methods were compared on the
same questions, so expect lower numbers with real users.

Full answers with Gemini Flash-Lite, all 116 questions:

| Check | Result |
|---|---|
| Real questions answered with a right citation | **89 of 97** |
| Real questions wrongly refused | 7 of 97 |
| Off-topic questions refused | **19 of 19** |

The app would rather refuse than guess. [evaluation/answer-results.md](evaluation/answer-results.md)
lists every wrong refusal with its cause, and what changed since the first run (83 of 97). I improved
the prompt after reading those first answers, so the numbers are a bit optimistic.

## How it works

    2016 PDF + amendments  ->  every version of every article, with dates
                           ->  one vector per paragraph, in Postgres (pgvector)

    question + date  ->  10 closest paragraphs that applied that day  ->  re-ranked
                     ->  language model answers from the whole articles
                     ->  citations checked  ->  answer, or refusal

Republika Srpska and Brčko have their own labour, pension and family laws. A rule in the code
makes questions about them search only the state consumer law. An answer is thrown away if it cites anything the model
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

To see any article on any date: `python -m zakonrag.show ZR 114 2020-05-01`

## Known limits

- Most texts come from the parliament's PDFs, not from the printed Službene novine. They
  contain typos ("radnog njesta" in Article 25 of the Labour Law), which are kept. Its Article 175 has no
  paragraph numbers there, although other copies number them.
- The 2018 act misquotes the phrase it deletes from Article 42(4) of the Labour Law. The code deletes the
  phrase that is really in the law; see the comment in `data/ZR/amendments.yaml`.
- The Constitutional Court found the 2018 change to Article 114 of the Labour Law unconstitutional in 2020
  (U-16/18), but the text was only changed in 2022. Those versions carry a note; the app
  does not decide which rule a court would have applied in between.
- The family law is an official combined text, so older versions of it are not available.
- Court decisions are only noted where I found them: Articles 114 (labour),
  116 (pensions) and 258 (family).
  At least two more about the pension law are not included.
- Renting a flat, inheritance, taxes, collective agreements and cantonal rules are not covered.
- Checked against the gazette registers up to August 2026. A new Labour Law was being prepared.
- A right citation doesn't guarantee a right explanation, so always read the article shown.
