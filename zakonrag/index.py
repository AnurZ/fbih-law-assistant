"""python -m zakonrag.index  ->  load the laws into Postgres with its vectors"""
import hashlib
from dataclasses import astuple, fields

import psycopg
from pgvector.psycopg import register_vector

from .chunks import Chunk, make_chunks
from .config import DATABASE_URL, EMBEDDING_MODEL
from .versions import build_all

# 'serbian' is Postgres's built-in stemmer. It covers Bosnian endings well enough:
# otpremnina, otpremninu and otpremnine all become "otpremnin".
#
# There is no vector index on purpose: with a few thousand rows Postgres compares them
# all in milliseconds, and the result is exact instead of approximate.
SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
DROP TABLE IF EXISTS provisions;
CREATE TABLE provisions (
    id         serial PRIMARY KEY,
    ref        text NOT NULL,
    law        text NOT NULL,
    law_name   text NOT NULL,
    article    text NOT NULL,
    title      text NOT NULL,
    context    text NOT NULL,
    text       text NOT NULL,
    valid_from date NOT NULL,
    valid_to   date,
    older      boolean NOT NULL,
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
                f"INSERT INTO provisions ({', '.join(f.name for f in fields(Chunk))}, embedding)"
                f" VALUES ({', '.join(['%s'] * (len(fields(Chunk)) + 1))})",
                [(*astuple(c), v) for c, v in zip(chunks, vectors)])
        conn.execute("DELETE FROM index_state")
        conn.execute("INSERT INTO index_state VALUES (%s)", (mark,))


def main():
    chunks = make_chunks(build_all())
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
