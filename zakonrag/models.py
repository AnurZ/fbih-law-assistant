"""The two search models. They load on first use, because loading takes a while."""
from functools import lru_cache

import numpy as np

from .config import EMBEDDING_MODEL, RERANKER_MODEL


def _fit_on_card(model):
    """On a graphics card, use half precision: half the memory, almost the same scores.
    Both models then fit on a 6 GB card."""
    return model.half() if model.device.type == "cuda" else model


@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer
    return _fit_on_card(SentenceTransformer(EMBEDDING_MODEL))


@lru_cache(maxsize=1)
def _reranker():
    from sentence_transformers import CrossEncoder
    return _fit_on_card(CrossEncoder(RERANKER_MODEL, max_length=1024))


def embed(texts: list[str]) -> np.ndarray:
    """One vector per text, scaled to length 1, so the dot product is the similarity."""
    return _embedder().encode(texts, normalize_embeddings=True, batch_size=16).astype(np.float32)


def rerank_scores(question: str, texts: list[str]) -> list[float]:
    """Reads question and text together. Slower than comparing vectors, but more precise."""
    return [float(s) for s in _reranker().predict([(question, t) for t in texts])]
