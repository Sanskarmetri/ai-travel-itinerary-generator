"""Google Gemini integration with retries and structured output.

The API key is sent in the ``x-goog-api-key`` header, never in the URL, so it
does not leak into access logs or proxy traces. Responses are parsed as JSON
and validated by :mod:`app.schemas.itinerary` before they are persisted.
"""
from __future__ import annotations

import json
import re
import time

import httpx

from .config import settings
from .prompts import ASSISTANT_SYSTEM_PROMPT, SYSTEM_PROMPT

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
RETRY_STATUS = {429, 500, 502, 503, 504}


def _endpoint(model: str) -> str:
    return f"{GEMINI_BASE}/{model}:generateContent"


def _headers() -> dict[str, str]:
    return {
        "Content-Type": "application/json",
        "x-goog-api-key": settings.gemini_api_key,
        "User-Agent": "wanderly-ai-travel-companion/2.0",
    }


def _extract_text(data: dict) -> str:
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Gemini returned no text content") from exc


def _clean_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise RuntimeError("Gemini output was not valid JSON")


def _usage(data: dict) -> dict:
    raw = data.get("usageMetadata") or {}
    return {
        "prompt_tokens": raw.get("promptTokenCount"),
        "candidate_tokens": raw.get("candidatesTokenCount"),
        "total_tokens": raw.get("totalTokenCount"),
        "model": settings.gemini_model,
    }


def _post(body: dict, timeout: float) -> dict:
    """POST with bounded exponential backoff for transient failures."""
    last_error: Exception | None = None
    attempts = settings.gemini_max_retries + 1
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        for attempt in range(attempts):
            try:
                response = client.post(_endpoint(settings.gemini_model), headers=_headers(), json=body)
                if response.status_code == 200:
                    return response.json()
                detail = response.text[:300]
                if response.status_code in RETRY_STATUS and attempt < attempts - 1:
                    time.sleep(settings.gemini_retry_backoff * (2 ** attempt))
                    continue
                raise RuntimeError(f"Gemini API HTTP {response.status_code}: {detail}")
            except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError) as exc:
                last_error = exc
                if attempt < attempts - 1:
                    time.sleep(settings.gemini_retry_backoff * (2 ** attempt))
                    continue
                raise RuntimeError(f"Gemini network error: {type(exc).__name__}") from exc
    raise RuntimeError(f"Gemini request failed: {type(last_error).__name__ if last_error else 'unknown error'}")


def generate_itinerary(user_prompt: str) -> dict:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.65,
            "topP": 0.9,
            "maxOutputTokens": 8192,
            "responseMimeType": "application/json",
        },
    }
    payload = _post(body, settings.gemini_timeout)
    parsed = _clean_json(_extract_text(payload))
    if not isinstance(parsed, dict) or "daily_itinerary" not in parsed:
        raise RuntimeError("Gemini output did not contain a daily_itinerary")
    parsed["ai_usage"] = _usage(payload)
    return parsed


def answer_question(question: str, context_prompt: str) -> str:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    body = {
        "systemInstruction": {"parts": [{"text": ASSISTANT_SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": context_prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 400},
    }
    payload = _post(body, min(settings.gemini_timeout, 30.0))
    return _extract_text(payload).strip()
