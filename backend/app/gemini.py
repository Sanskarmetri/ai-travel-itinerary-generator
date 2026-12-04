"""Direct Google Gemini integration (used when n8n is not configured)."""
from __future__ import annotations

import json
import re

import httpx

from .config import settings
from .prompts import ASSISTANT_SYSTEM_PROMPT, SYSTEM_PROMPT


def _endpoint(model: str) -> str:
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={settings.gemini_api_key}"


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
    with httpx.Client(timeout=60, follow_redirects=True) as client:
        response = client.post(_endpoint(settings.gemini_model), json=body)
    if response.status_code != 200:
        detail = response.text[:300]
        raise RuntimeError(f"Gemini API HTTP {response.status_code}: {detail}")
    parsed = _clean_json(_extract_text(response.json()))
    if not isinstance(parsed, dict) or "daily_itinerary" not in parsed:
        raise RuntimeError("Gemini output did not contain a daily_itinerary")
    return parsed


def answer_question(question: str, context_prompt: str) -> str:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")
    body = {
        "systemInstruction": {"parts": [{"text": ASSISTANT_SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": context_prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 400},
    }
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        response = client.post(_endpoint(settings.gemini_model), json=body)
    if response.status_code != 200:
        raise RuntimeError(f"Gemini API HTTP {response.status_code}: {response.text[:200]}")
    return _extract_text(response.json()).strip()
