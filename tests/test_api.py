import re

import pytest
from fastapi.testclient import TestClient

from tests.conftest import fake_embed, fake_rerank
from zakonrag import api, models


@pytest.fixture
def client(test_db_url, monkeypatch):
    monkeypatch.setattr(models, "embed", fake_embed)
    monkeypatch.setattr(models, "rerank_scores", fake_rerank)
    monkeypatch.setattr(api, "DATABASE_URL", test_db_url)
    monkeypatch.setattr(api, "get_llm", lambda: lambda system, prompt: {
        "answerable": True, "answer": "Šest mjeseci.", "citations": ["ZR 21(2)"]})
    with TestClient(api.app) as c:
        yield c


def test_ask(client):
    r = client.post("/api/ask", json={"question": "Koliko traje probni rad?", "day": "2026-12-22"}).json()
    assert r["status"] == "answered" and r["citations"][0]["ref"] == "ZR 21(2)"


@pytest.mark.parametrize("body", [{}, {"question": "x"}, {"question": "a" * 501}, {"question": "dobro", "day": "juče"}])
def test_bad_input_is_rejected(client, body):
    assert client.post("/api/ask", json=body).status_code == 422


def test_article_history(client):
    assert [v["source"] for v in client.get("/api/articles/ZR/114").json()] == ["26/16", "89/18", "44/22"]
    assert client.get("/api/articles/ZR/999").status_code == 404


def test_page_and_health(client):
    assert "Pitaj zakone FBiH" in client.get("/").text
    assert client.get("/health").json()["provisions"] > 2900
    assert len(client.get("/api/laws").json()) == 8


def test_page_has_a_picture_and_a_font_for_everything_it_names(client):
    page = client.get("/").text
    for law in client.get("/api/laws").json():
        assert f'id="pic-{law["topic"]}"' in page
    for file in re.findall(r"url\((/static/[^)]+)\)", page):
        assert client.get(file).status_code == 200
