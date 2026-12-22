"""Settings from environment variables, with .env as a fallback."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_env_file(path: Path = ROOT / ".env") -> None:
    if not path.exists():
        return
    for line in path.read_text("utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.strip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip())


_load_env_file()

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://law:law@localhost:5433/law")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "gemini")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-3.5-flash-lite")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "")

EMBEDDING_MODEL = "BAAI/bge-m3"
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"

CANDIDATES = 10         # how many provisions the re-ranker reads
CONTEXT_SIZE = 6        # how many of the best provisions we keep; the model reads their whole articles
MIN_SCORE = 0.0042      # below this re-ranker score we refuse; suggested by evaluate.py
