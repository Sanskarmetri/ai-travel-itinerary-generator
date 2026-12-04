import json

from app.config import settings


def test_health_and_config(client):
    assert client.get("/api/health").json()["status"] == "ok"
    config = client.get("/api/config").json()
    assert "gemini" in config["services"]
    assert "n8n" in config["services"]
    assert "GEMINI_API_KEY" not in json.dumps(config)


def test_generate_coorg_and_retrieve(client, coorg_payload):
    response = client.post("/api/itineraries/generate", json=coorg_payload)
    assert response.status_code == 200
    trip = response.json()
    assert trip["itinerary"]["destination"].startswith("Coorg")
    assert len(trip["itinerary"]["daily_itinerary"]) == 3
    assert trip["itinerary"]["budget_verdict"]["fits_budget"] is True
    assert client.get(f"/api/itineraries/{trip['id']}").json()["id"] == trip["id"]
    assert any(t["id"] == trip["id"] for t in client.get("/api/itineraries").json())


def test_generate_mysuru(client, mysuru_payload):
    trip = client.post("/api/itineraries/generate", json=mysuru_payload).json()
    assert trip["itinerary"]["destination"].startswith("Mysuru")
    assert len(trip["itinerary"]["daily_itinerary"]) == 2
    assert trip["itinerary"]["budget_verdict"]["fits_budget"] is True


def test_generate_goa_honest_budget(client, goa_payload):
    trip = client.post("/api/itineraries/generate", json=goa_payload).json()
    assert trip["itinerary"]["destination"] == "Goa"
    assert trip["itinerary"]["budget_verdict"]["fits_budget"] is False
    assert trip["itinerary"]["budget_breakdown"]["total"] > goa_payload["budget_inr"]


def test_insufficient_budget_never_claims_fit(client, coorg_payload):
    payload = {**coorg_payload, "budget_inr": 500}
    trip = client.post("/api/itineraries/generate", json=payload).json()
    assert trip["itinerary"]["budget_verdict"]["fits_budget"] is False
    assert trip["fits_budget"] is False


def test_invalid_destination_api(client, coorg_payload):
    response = client.post("/api/itineraries/generate", json={**coorg_payload, "destination": "Narnia"})
    assert response.status_code == 422
    assert "Unsupported destination" in json.dumps(response.json())


def test_missing_field_api(client, coorg_payload):
    payload = {k: v for k, v in coorg_payload.items() if k != "travellers"}
    assert client.post("/api/itineraries/generate", json=payload).status_code == 422


def test_save_pdf_share_and_assistant(client, coorg_payload):
    trip = client.post("/api/itineraries/generate", json=coorg_payload).json()
    trip_id = trip["id"]
    assert client.post(f"/api/itineraries/{trip_id}/save").json()["saved"] is True
    assert client.post(f"/api/itineraries/{trip_id}/save").json()["saved"] is False
    pdf = client.get(f"/api/itineraries/{trip_id}/pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    token = client.post(f"/api/itineraries/{trip_id}/share").json()["share_token"]
    assert client.get(f"/api/shared/{token}").json()["id"] == trip_id
    answer = client.post(f"/api/itineraries/{trip_id}/assistant", json={"question": "What does it cost?"}).json()
    assert "estimate" in answer["answer"].lower()
    assert answer["source"] == "local_context"


def test_email_not_configured_returns_503(client, coorg_payload):
    trip = client.post("/api/itineraries/generate", json=coorg_payload).json()
    response = client.post(f"/api/itineraries/{trip['id']}/email", json={"email": "someone@example.com"})
    if not (settings.smtp_host and settings.smtp_user and settings.smtp_password):
        assert response.status_code == 503
        assert "not configured" in response.json()["detail"]
    else:
        assert response.status_code in (200, 502)
