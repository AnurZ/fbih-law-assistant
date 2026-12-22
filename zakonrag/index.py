"""python -m zakonrag.index  ->  load the law into Postgres with its vectors"""
import hashlib

import psycopg
from pgvector.psycopg import register_vector

from .chunks import Chunk, make_chunks
from .config import DATABASE_URL, EMBEDDING_MODEL
from .versions import build

# 'serbian' is Postgres's built-in stemmer. It covers Bosnian endings well enough:
# otpremnina, otpremninu and otpremnine all become "otpremnin".
#
# There is no vector index on purpose: with about 600 rows Postgres compares them
# all in milliseconds, and the result is exact instead of approximate.
SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
DROP TABLE IF EXISTS provisions;
CREATE TABLE provisions (
    id         serial PRIMARY KEY,
    ref        text NOT NULL,
    article    text NOT NULL,
    title      text NOT NULL,
    context    text NOT NULL,
    text       text NOT NULL,
    valid_from date NOT NULL,
    valid_to   date,
    source     text NOT NULL,
    note       text,
    embedding  vector({dim}) NOT NULL,
    words      tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('serbian', title), 'A') ||
        setweight(to_tsvector('serbian', text), 'B')) STORED
);
CREATE INDEX ON provisions USING gin (words);
CREATE TABLE IF NOT EXISTS index_state (fingerprint text NOT NULL);
"""


def fingerprint(chunks: list[Chunk]) -> str:
    return hashlib.sha256(repr((EMBEDDING_MODEL, SCHEMA, chunks)).encode()).hexdigest()


def is_current(conn, mark: str) -> bool:
    if conn.execute("SELECT to_regclass('index_state')").fetchone()[0] is None:
        return False
    return conn.execute("SELECT 1 FROM index_state WHERE fingerprint = %s", (mark,)).fetchone() is not None


def index(conn, chunks: list[Chunk], embed, mark: str = "") -> None:
    vectors = embed([c.search_text() for c in chunks])
    with conn.transaction():        # readers keep the old table until this commits
        conn.execute(SCHEMA.format(dim=len(vectors[0])))
        register_vector(conn)
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO provisions (ref, article, title, context, text, valid_from, valid_to, source, note, embedding)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                [(c.ref, c.article, c.title, c.context, c.text, c.valid_from, c.valid_to, c.source, c.note, v)
                 for c, v in zip(chunks, vectors)])
        conn.execute("DELETE FROM index_state")
        conn.execute("INSERT INTO index_state VALUES (%s)", (mark,))


def main():
    chunks = make_chunks(build())
    mark = fingerprint(chunks)
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        if is_current(conn, mark):
            print("Index is up to date.")
            return
        from .models import embed
        print(f"Indexing {len(chunks)} provisions. The first run also downloads the models...")
        index(conn, chunks, embed, mark)
    print("Done.")


if __name__ == "__main__":
    main()
