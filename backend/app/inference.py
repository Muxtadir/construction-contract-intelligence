import json, time
import httpx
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


class InferenceError(RuntimeError):
    pass


def _post(path, payload, timeout=90):
    try:
        with httpx.Client(timeout=timeout) as client:
            return client.post(f"{OLLAMA_URL}{path}", json=payload)
    except Exception as e:
        raise InferenceError(f"Ollama unavailable: {e}") from e


def _openai_post(url, payload, timeout=120):
    headers = {
        "Authorization": f"Bearer {(EMBEDDING_API_KEY if url.endswith('/embeddings') else GROQ_API_KEY)}",
        "Content-Type": "application/json",
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            return client.post(url, headers=headers, json=payload)
    except Exception as e:
        raise InferenceError(f"Hosted inference unavailable: {e}") from e


def embed(texts):
    started = time.perf_counter()
    if EMBEDDING_API_URL and EMBEDDING_API_KEY:
        response = _openai_post(
            EMBEDDING_API_URL.rstrip("/") + "/embeddings",
            {"model": EMBED_MODEL, "input": texts},
            timeout=120,
        )
        if response.status_code != 200:
            raise InferenceError(response.text)
        vectors = [x["embedding"] for x in response.json()["data"]]
        return vectors, {
            "provider": "openai-compatible",
            "model": EMBED_MODEL,
            "mode": "cloud",
            "latency_ms": round((time.perf_counter() - started) * 1000),
        }
    response = _post("/api/embed", {"model": EMBED_MODEL, "input": texts}, timeout=120)
    if response.status_code != 200:
        raise InferenceError(response.text)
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
            raise InferenceError(response.text)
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
        raise InferenceError(response.text)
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
