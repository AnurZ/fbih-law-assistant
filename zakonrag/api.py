"""The web app: uvicorn zakonrag.api:app"""
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .answer import answer
from .config import DATABASE_URL
from .llm import get_llm
from .search import Search
from .versions import build_all, laws

HERE = Path(__file__).parent
PAGE = HERE / "page.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    from .models import embed, rerank_scores
    app.state.embed, app.state.rerank_scores, app.state.llm = embed, rerank_scores, get_llm()
    embed(["test"])                     # load both models before the first visitor
    rerank_scores("test", ["test"])
    app.state.versions = build_all()
    yield


app = FastAPI(title="fbih-law-assistant", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=HERE / "static"))     # the font


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    day: date | None = None


@app.get("/", include_in_schema=False)
def page():
    return FileResponse(PAGE)


@app.get("/health")
def health():
    with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
        return {"provisions": conn.execute("SELECT count(*) FROM provisions").fetchone()[0]}


@app.post("/api/ask")
def ask(body: Question, request: Request):
    state = request.app.state
    day = body.day or date.today()
    with psycopg.connect(DATABASE_URL) as conn:
        search = Search(conn, state.embed, state.rerank_scores)
        result = answer(body.question.strip(), day, search, state.llm)
    return {"day": day, **asdict(result)}


@app.get("/api/laws")
def list_laws():
    return [{"id": law.id, "name": law.name, "topic": law.topic} for law in laws().values()]


@app.get("/api/articles/{law}/{number}")
def article_history(law: str, number: str, request: Request):
    """Every version of one article, oldest first."""
    versions = [v for v in request.app.state.versions if v.law.id == law and v.article.number == number]
    if not versions:
        raise HTTPException(404, f"{law} {number} ne postoji.")
    return [{"title": v.article.title, "valid_from": v.valid_from, "valid_to": v.valid_to,
             "source": v.source, "note": v.note,
             "paragraphs": [{"number": p.number, "text": p.full_text()} for p in v.article.paragraphs]}
            for v in versions]
