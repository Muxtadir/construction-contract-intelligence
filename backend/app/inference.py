import json, time
import httpx
import random
from collections import Counter

from .config import (
    OLLAMA_URL,
    LLM_MODEL,
    EMBED_MODEL,
    INFERENCE_PROVIDER,
    GROQ_API_KEY,
    GROQ_MODEL,
    EMBEDDING_API_URL,
    EMBEDDING_API_KEY,
)


network = Counter()


def send(client, url, payload, headers=None):
    for attempt in range(3):
        try:
            response = client.post(url, json=payload, headers=headers)
            if response.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                return response
        except httpx.TransportError:
            if attempt == 2:
                raise InferenceError("Connection failed") from None
        network["retries"] += 1
        time.sleep(0.2 * 2**attempt + random.uniform(0, 0.15))


class InferenceError(RuntimeError):
    pass


def _post(path, payload, timeout=90):
    try:
        with httpx.Client(timeout=timeout) as client:
            return send(client, f"{OLLAMA_URL}{path}", payload)
    except Exception as e:
        raise InferenceError("Ollama unavailable") from e


def _openai_post(url, payload, timeout=120):
    headers = {
        "Authorization": f"Bearer {(EMBEDDING_API_KEY if url.endswith('/embeddings') else GROQ_API_KEY)}",
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            return send(client, url, payload, headers)
    except Exception as e:
        raise InferenceError("Hosted inference unavailable") from e


def embed(texts):
    started = time.perf_counter()
    if EMBEDDING_API_URL and EMBEDDING_API_KEY:
        response = _openai_post(
            EMBEDDING_API_URL.rstrip("/") + "/embeddings",
            {"model": EMBED_MODEL, "input": texts},
            timeout=120,
        )
        if response.status_code != 200:
            raise InferenceError(f"Provider status {response.status_code}")
        vectors = [x["embedding"] for x in response.json()["data"]]
        return vectors, {
            "provider": "openai-compatible",
            "model": EMBED_MODEL,
            "mode": "cloud",
            "latency_ms": round((time.perf_counter() - started) * 1000),
        }
    response = _post("/api/embed", {"model": EMBED_MODEL, "input": texts}, timeout=120)
    if response.status_code != 200:
        raise InferenceError(f"Provider status {response.status_code}")
    data = response.json()
    vectors = data.get("embeddings") or [data.get("embedding")]
    return vectors, {
        "provider": "ollama",
        "model": EMBED_MODEL,
        "mode": "local",
        "latency_ms": round((time.perf_counter() - started) * 1000),
    }


def generate(prompt, schema=None):
    started = time.perf_counter()
    payload = {
        "model": LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 220},
    }
    if schema:
        payload["format"] = schema if isinstance(schema, dict) else "json"
    if INFERENCE_PROVIDER == "groq" and not GROQ_API_KEY:
        raise InferenceError("Provider not configured")
    if GROQ_API_KEY and INFERENCE_PROVIDER in ("auto", "groq"):
        messages = [
            {
                "role": "system",
                "content": "You are a careful construction document assistant. Return only the requested JSON when asked.",
            },
            {"role": "user", "content": prompt},
        ]
        response = _openai_post(
            "https://api.groq.com/openai/v1/chat/completions",
            {
                "model": GROQ_MODEL,
                "messages": messages,
                "temperature": 0.1,
                "max_tokens": 500,
                "response_format": {"type": "json_object"} if schema else None,
            },
            timeout=90,
        )
        if response.status_code != 200:
            raise InferenceError(f"Provider status {response.status_code}")
        text = response.json()["choices"][0]["message"]["content"].strip()
        parsed = None
        if schema:
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError as e:
                raise InferenceError(f"Structured output invalid: {e}") from e
        usage = response.json().get("usage", {})
        return parsed or text, {
            "provider": "groq",
            "model": GROQ_MODEL,
            "mode": "cloud",
            "latency_ms": round((time.perf_counter() - started) * 1000),
            "token_usage": usage,
        }
    response = _post("/api/generate", payload, timeout=45)
    if response.status_code != 200:
        raise InferenceError(f"Provider status {response.status_code}")
    text = response.json().get("response", "").strip()
    parsed = None
    if schema:
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as e:
            raise InferenceError(f"Structured output invalid: {e}") from e
    return parsed or text, {
        "provider": "ollama",
        "model": LLM_MODEL,
        "mode": "local",
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "token_usage": {
            k: response.json().get(k) for k in ("prompt_eval_count", "eval_count")
        },
    }
