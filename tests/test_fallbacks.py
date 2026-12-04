"""Tests 6 & 7: Gemini API unavailable and n8n webhook unavailable."""
from app import orchestrator
from app.config import settings


def test_gemini_unavailable_falls_back(client, coorg_payload, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "invalid-key-for-test")
    trip = client.post("/api/itineraries/generate", json=coorg_payload).json()
    assert trip["mode"] == "mock"
    assert any("Gemini API unavailable" in w for w in trip["warnings"])
    assert trip["itinerary"]["daily_itinerary"]


def test_n8n_unavailable_falls_back(client, coorg_payload, monkeypatch):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "http://127.0.0.1:9/webhook/missing")
    trip = client.post("/api/itineraries/generate", json=coorg_payload).json()
    assert trip["mode"] == "mock"
    assert any("n8n webhook unavailable" in w for w in trip["warnings"])


def test_weather_unavailable_is_disclosed(client, coorg_payload, monkeypatch):
    monkeypatch.setattr(orchestrator.weather_api, "get_weather", lambda *a, **k: {"available": False, "note": "Weather API disabled in test.", "daily": []})
    trip = client.post("/api/itineraries/generate", json=coorg_payload).json()
    assert trip["weather"]["available"] is False
    assert "Weather API disabled in test." in trip["warnings"]


def test_n8n_callback_requires_token(client, coorg_payload):
    payload = {"itinerary": {"destination": "Coorg", "daily_itinerary": [], "budget_breakdown": {"total": 100}}, "mode": "n8n"}
    assert client.post("/api/n8n/itineraries", json=payload).status_code == 401
    response = client.post("/api/n8n/itineraries", json={**payload, "request_id": "req_test_callback"}, headers={"X-Internal-Token": settings.internal_api_token})
    assert response.status_code == 200
    assert response.json()["status"] == "saved"
