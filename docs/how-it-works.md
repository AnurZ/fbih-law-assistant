# How it works

Read this next to the code, in this order. Each part has the idea, the file, and
something to try. Commands run from the project folder.

## The path of one question

    question + date
        -> search.py    the 10 closest provisions by meaning, then re-ranked
        -> answer.py    too low a score? refuse
        -> llm.py       the model reads the articles of the 6 best results, replies in JSON
        -> answer.py    did it cite only what it was given? if not, show only the law
        -> page.html    the answer, next to the law with the used parts marked

This is RAG, retrieval-augmented generation: find the right text first, then let a
language model answer from that text instead of from memory.

## 1. From PDF to articles: `pdf_text.py`, `parser.py`

The PDF is just lines of text. The parser finds the lines "Član N.", and inside each
article looks for "(1)", "(2)" and "a.", "b.".

Each law has its own folder in `data/`, and `data/laws.yaml` says how its PDF is laid out,
for example where the titles are printed. Adding a law means a new folder and a new entry there.

- **Why not split every 500 characters, like most tutorials?** A legal rule lives in one
  stav. Splitting in the middle can separate a rule from its exception, and then you
  can't cite it exactly either.
- **The tricky part:** an article's title is printed *above* its number, so it first looks
  like the end of the previous article. See `split_heading`.
- **Another trap:** a wrapped line can start with "157. stav 1.)" and look like list item
  157. `next_label` only accepts the number that should come next.
- **The oldest PDF:** the 2006 consumer law uses a font from before Unicode, so "potrošač" comes
  out as "potro{a~". `laws.yaml` lists which sign stands for which letter.

## 2. Versions: `amendments.yaml`, `versions.py`

Every article has a list of versions with `valid_from` and `valid_to`. `valid_to` is the
first day the version no longer applies, so two versions never overlap.
`replace_exactly` stops the build if the text to change isn't there exactly as often as expected. That
check found a mistake in the 2018 act itself.

Try: `python -m zakonrag.show ZR 114 2020-05-01`, then without the date.

## 3. Pieces and the database: `chunks.py`, `index.py`

One piece is one stav. The name of the law and the title are added to what the models read, because "ne može
trajati duže od šest mjeseci" means little without "Probni rad". Articles added by later
acts have no title, so their first stav is used instead. The 73 fines in
Article 171 of the Labour Law are split, because one vector can't describe 73 subjects.

An **embedding** is a list of 1,024 numbers that describes what a text means. Texts with
similar meaning get similar numbers. The vectors are stored in Postgres with pgvector.

## 4. Search: `search.py`

- **Keyword** finds the same words. Strong for exact terms, blind to synonyms.
- **Vector** finds the same meaning. It connects "minimalac" with "najniža plaća".
- **Hybrid** merges the two lists by position (reciprocal rank fusion), because their
  scores are on different scales. It is often recommended, but here it did *worse* than
  vector search alone: people write "plata" and "šef" where the law says "plaća" and
  "poslodavac", so the keyword list is weak and pulls the good one down.
- **Re-ranking:** embeddings are made for the question and the text separately. The
  re-ranker reads both *together*, which is more precise but slow, so it only sees
  the best 10. The app uses vector search plus re-ranking.

- **Search small, read big:** we search single stavovi, but `whole_articles` then gives the
  model the complete articles. For "can I sue without asking the firm first?", search
  found stav 2 of Article 114, while the exception is in stav 3.

All of them filter by date inside the SQL query, so an old version can't get through.

## 5. Answers: `answer.py`, `llm.py`

Read `answer()` line by line. It is the most important function here. The model's
citations are checked against the provisions we gave it, and the law text on the page
comes from the database, never from the model.

Why is Republika Srpska handled by a rule in the code? Because the prompt already said to refuse,
and a small test model answered anyway. A prompt is a request; code is a guarantee. The rule
only leaves the state consumer law in the search, because that one applies everywhere.

What this does **not** guarantee: the model can cite the right article and still explain
it badly. That's why the text of the law is always shown.

## 6. Measuring: `evaluate.py`, `questions.yaml`

- **First / top 3 / top 6:** how often a right provision is in those places. Top 6
  matters most, because the language model reads the articles of the first six.
- **MRR:** the average of 1/position. First place counts 1, second 0.5, third 0.33.
- **dev and test halves:** the refusal threshold is chosen on one half and reported on
  the other. Choosing and reporting on the same questions would look better than it is.

## Questions you may get in an interview

1. Many guides recommend hybrid search. Why don't you use it?
2. How do you stop the model from inventing an article?
3. What happens when the law changes?
4. How do you know it works? What are the weak spots of your test set?
5. Why is there no vector index? (See the comment in `index.py`.)
6. What got harder when the project grew from one law to eight?
7. What would you change for 1,000 laws?

Try to answer each one out loud before looking at the code.
