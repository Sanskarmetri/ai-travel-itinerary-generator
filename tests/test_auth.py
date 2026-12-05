"""Authentication and per-account trip isolation tests."""
from __future__ import annotations

import uuid


def _register(client, name="Test Traveller"):
    email = f"traveler-{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": "correct-horse-battery"},
    )
    assert response.status_code == 200, response.text
    return response.json(), email


def _headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_and_me(client):
    created, email = _register(client)
    assert created["user"]["email"] == email
    assert "password_hash" not in created["user"]
    me = client.get("/api/auth/me", headers=_headers(created["token"]))
    assert me.status_code == 200
    assert me.json()["id"] == created["user"]["id"]

    login = client.post(
        "/api/auth/login",
        json={"email": email.upper(), "password": "correct-horse-battery"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == created["user"]["id"]

    wrong = client.post(
        "/api/auth/login",
        json={"email": email, "password": "definitely-wrong"},
    )
    assert wrong.status_code == 401
    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Someone", "email": email, "password": "another-password"},
    )
    assert duplicate.status_code == 409


def test_invalid_token_is_rejected_not_ignored(client):
    response = client.get("/api/itineraries", headers=_headers("not-a-real-token"))
    assert response.status_code == 401
    anonymous = client.get("/api/itineraries")
    assert anonymous.status_code == 200


def test_account_trips_are_isolated(client, coorg_payload):
    first, _ = _register(client)
    second, _ = _register(client)
    trip = client.post(
        "/api/itineraries/generate",
        json=coorg_payload,
        headers=_headers(first["token"]),
    ).json()
    assert trip["user_id"] == first["user"]["id"]

    own = client.get("/api/itineraries", headers=_headers(first["token"]))
    assert any(item["id"] == trip["id"] for item in own.json())
    other = client.get("/api/itineraries", headers=_headers(second["token"]))
    assert all(item["id"] != trip["id"] for item in other.json())

    anonymous = client.get("/api/itineraries")
    assert all(item["id"] != trip["id"] for item in anonymous.json())

    hidden = client.get(f"/api/itineraries/{trip['id']}", headers=_headers(second["token"]))
    assert hidden.status_code == 404
    accessible = client.get(f"/api/itineraries/{trip['id']}", headers=_headers(first["token"]))
    assert accessible.status_code == 200


def test_auth_config_flag_matches_environment(client):
    config = client.get("/api/config").json()
    assert config["features"]["authentication"] is True
    assert config["features"]["auth_token_ttl_hours"] >= 1

def test_other_accounts_cannot_replan_owned_trip(client, coorg_payload):
    owner, _ = _register(client)
    outsider, _ = _register(client)
    trip = client.post(
        "/api/itineraries/generate",
        json=coorg_payload,
        headers=_headers(owner["token"]),
    ).json()
    payload = {"additional_requirements": "Make day two indoor."}

    assert client.post(f"/api/itineraries/{trip['id']}/replan", json=payload).status_code == 404
    assert client.post(
        f"/api/itineraries/{trip['id']}/replan",
        json=payload,
        headers=_headers(outsider["token"]),
    ).status_code == 404

    revised = client.post(
        f"/api/itineraries/{trip['id']}/replan",
        json=payload,
        headers=_headers(owner["token"]),
    )
    assert revised.status_code == 200
    assert revised.json()["user_id"] == owner["user"]["id"]
