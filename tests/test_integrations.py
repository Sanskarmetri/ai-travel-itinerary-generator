"""Mocked success paths for the paid integrations.

No test here contacts Google. The goal is to verify request shape, retry
behaviour, response validation, and cache behaviour without incurring billing.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app import gemini, places
from app.schemas.itinerary import validate_itinerary_plan


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text or str(self._payload)

    def json(self):
        return self._payload


class FakeClient:
    def __init__(self, responses, calls=None):
        self.responses = list(responses)
        self.calls = calls if calls is not None else []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def _next(self):
        if not self.responses:
            raise AssertionError("unexpected HTTP call")
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def post(self, url, **kwargs):
        self.calls.append(("POST", url, kwargs))
        return self._next()

    def get(self, url, **kwargs):
        self.calls.append(("GET", url, kwargs))
        return self._next()


def _plan():
    return {
        "destination": "Coorg",
        "starting_location": "Bengaluru",
        "duration": 1,
        "overview": "A test plan.",
        "daily_itinerary": [
            {
                "day": 1,
                "title": "Day 1",
                "activities": [
                    {
                        "time": "09:00",
                        "place": "Abbey Falls",
                        "description": "Waterfall visit.",
                        "estimated_cost": 100,
                        "travel_duration": "30 min",
                    }
                ],
            }
        ],
        "budget_breakdown": {
            "transport": 500,
            "accommodation": 500,
            "food": 300,
            "activities": 100,
            "miscellaneous": 100,
            "total": 1500,
        },
        "travel_tips": [],
        "packing_suggestions": [],
        "alternative_activities": [],
    }


def test_structured_itinerary_rejects_empty_days():
    with pytest.raises(ValueError):
        validate_itinerary_plan({"destination": "Coorg", "duration": 1, "daily_itinerary": []})


def test_gemini_retries_and_uses_header(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MAX_RETRIES", "1")
    monkeypatch.setenv("GEMINI_RETRY_BACKOFF_SECONDS", "0")
    calls = []
    payload = {
        "candidates": [{"content": {"parts": [{"text": __import__("json").dumps(_plan())}]}}],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 200, "totalTokenCount": 300},
    }
    fake = FakeClient([FakeResponse(503, text="temporary"), FakeResponse(200, payload)], calls)

    monkeypatch.setattr(gemini.httpx, "Client", lambda **kwargs: fake)
    result = gemini.generate_itinerary("Plan a trip")

    assert result["destination"] == "Coorg"
    assert result["ai_usage"]["total_tokens"] == 300
    assert len(calls) == 2
    method, url, kwargs = calls[0]
    assert method == "POST"
    assert "key=" not in url
    assert kwargs["headers"]["x-goog-api-key"] == "test-key"


def test_places_maps_fields_and_caches(monkeypatch):
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "places-key")
    monkeypatch.setenv("PLACES_CACHE_TTL_SECONDS", "900")
    places.clear_cache()
    calls = []
    payload = {
        "places": [
            {
                "id": "place-1",
                "displayName": {"text": "Abbey Falls"},
                "rating": 4.5,
                "userRatingCount": 1200,
                "formattedAddress": "Madikeri, Karnataka",
                "location": {"latitude": 12.4, "longitude": 75.7},
                "types": ["tourist_attraction"],
                "regularOpeningHours": {"weekdayDescriptions": ["Monday: 9:00 AM – 5:00 PM"]},
                "googleMapsUri": "https://maps.example/place-1",
            }
        ]
    }
    fake = FakeClient([FakeResponse(200, payload)], calls)
    monkeypatch.setattr(places.httpx, "Client", lambda **kwargs: fake)

    rows, quality = places.get_places("Coorg", categories=["attractions"], max_results=2)
    assert quality["available"] is True
    assert rows[0]["place_id"] == "place-1"
    assert rows[0]["latitude"] == 12.4
    assert rows[0]["opening_hours"] == ["Monday: 9:00 AM – 5:00 PM"]
    assert calls[0][2]["headers"]["X-Goog-Api-Key"] == "places-key"

    # A second identical request should be served from the cache.
    rows2, quality2 = places.get_places("Coorg", categories=["attractions"], max_results=2)
    assert rows2 == rows
    assert quality2["cache"] == "hit"
    assert len(calls) == 1


def test_places_without_key_is_unavailable(monkeypatch):
    monkeypatch.delenv("GOOGLE_PLACES_API_KEY", raising=False)
    places.clear_cache()
    rows, quality = places.get_places("Coorg")
    assert rows == []
    assert quality["available"] is False
    assert "not configured" in quality["source"]


def test_places_nearby_request_shape(monkeypatch):
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "places-key")
    places.clear_cache()
    calls = []
    fake = FakeClient([FakeResponse(200, {"places": []})], calls)
    monkeypatch.setattr(places.httpx, "Client", lambda **kwargs: fake)

    rows, quality = places.search_nearby(12.97, 77.59, category="restaurants", radius_m=2000)
    assert rows == []
    assert quality["available"] is True
    body = calls[0][2]["json"]
    assert body["locationRestriction"]["circle"]["radius"] == 2000
    assert "restaurant" in body["includedTypes"]
