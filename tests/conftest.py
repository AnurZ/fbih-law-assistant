"""Stand-ins for the large models, and a separate test database."""
import os
import re
import zlib

import numpy as np
import psycopg
import pytest

from zakonrag.chunks import make_chunks
from zakonrag.config import DATABASE_URL
from zakonrag.index import index
from zakonrag.search import Search
from zakonrag.versions import build_all


def stems(text):
    return {w[:5] for w in re.findall(r"\w{4,}", text.lower())}


def fake_embed(texts):
    """Similar words give similar vectors. Good enough to test the plumbing."""
    vectors = np.zeros((len(texts), 2048), dtype=np.float32)
    for row, text in zip(vectors, texts):
        for stem in stems(text):
            row[zlib.crc32(stem.encode()) % 2048] += 1
        row /= np.linalg.norm(row) or 1
        if not row.any():
            row[0] = 1
    return vectors


def fake_rerank(question, texts):
    q = stems(question)
    return [len(q & stems(t)) / (len(q) or 1) for t in texts]


@pytest.fixture(scope="session")
def test_db_url():
    url = DATABASE_URL.rsplit("/", 1)[0] + "/law_test"
    try:
        with psycopg.connect(DATABASE_URL, autocommit=True, connect_timeout=3) as conn:
            conn.execute("DROP DATABASE IF EXISTS law_test")
            conn.execute("CREATE DATABASE law_test")
    except psycopg.OperationalError:
        if os.environ.get("REQUIRE_DB"):
            raise
        pytest.skip("no database; start it with: docker compose up -d db")
    with psycopg.connect(url, autocommit=True) as conn:
        index(conn, make_chunks(build_all()), fake_embed)
    return url


@pytest.fixture
def search(test_db_url):
    with psycopg.connect(test_db_url) as conn:
        yield Search(conn, fake_embed, fake_rerank)
