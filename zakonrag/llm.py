"""Talk to a language model. Every provider returns a parsed JSON object."""
import json
import time

import httpx

from . import config


class LLMError(Exception):
    pass


SCHEMA = {
    "type": "object",
    "properties": {
        "answerable": {"type": "boolean"},
        "answer": {"type": "string"},
        "citations": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answerable", "answer", "citations"],
}


def _post(url: str, headers: dict, body: dict) -> dict:
    for wait in (1, 3, None):       # free models are often overloaded for a moment
        try:
            response = httpx.post(url, headers=headers, json=body, timeout=60)
        except httpx.HTTPError as e:
            raise LLMError(f"no connection to the model ({type(e).__name__})") from e
        if response.status_code not in (500, 502, 503, 504) or wait is None:
            break
        time.sleep(wait)
    if response.status_code == 429:
        raise LLMError("the model's request limit is used up, try again later")
    if response.status_code >= 400:
        raise LLMError(f"the model returned error {response.status_code}")
    return response.json()


def ask_gemini(system: str, prompt: str) -> dict:
    data = _post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{config.LLM_MODEL}:generateContent",
        {"x-goog-api-key": config.LLM_API_KEY},
        {"systemInstruction": {"parts": [{"text": system}]},
         "contents": [{"role": "user", "parts": [{"text": prompt}]}],
         "generationConfig": {"temperature": 0, "responseMimeType": "application/json",
                              "responseSchema": SCHEMA}})
    return _parse(lambda: "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]))


def ask_openai(system: str, prompt: str) -> dict:
    data = _post(
        config.LLM_BASE_URL.rstrip("/") + "/chat/completions",
        {"Authorization": f"Bearer {config.LLM_API_KEY or 'none'}"},
        {"model": config.LLM_MODEL, "temperature": 0, "response_format": {"type": "json_object"},
         "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]})
    return _parse(lambda: data["choices"][0]["message"]["content"])


def _parse(get_text) -> dict:
    try:
        result = json.loads(get_text())
        return {"answerable": bool(result["answerable"]), "answer": str(result["answer"]),
                "citations": [str(c) for c in result["citations"]]}
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise LLMError("the model's reply was not in the expected format") from e


def get_llm():
    """The configured model, or None when the app should only show the articles."""
    if config.LLM_PROVIDER == "openai":
        return ask_openai if config.LLM_BASE_URL else None
    return ask_gemini if config.LLM_API_KEY else None
