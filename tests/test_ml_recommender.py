"""Tests for the genuinely implemented content-based recommender."""
from __future__ import annotations

import math

from app.ml.evaluate import evaluate
from app.ml.recommender import MODEL_VERSION, WEIGHTS, clear_model_cache, load_dataset, recommend


def base_request(**overrides):
    payload = {
        "destination": "Coorg",
        "interests": ["Nature", "Photography"],
        "budget_inr": 12_000,
        "duration_days": 3,
        "travel_type": "Friends",
        "accommodation": "Mid-range",
        "transportation": "Car",
        "additional_requirements": "Avoid long treks",
    }
    payload.update(overrides)
    return payload


def test_dataset_is_documented_and_has_no_duplicate_ids():
    clear_model_cache()
    dataset = load_dataset()
    assert dataset["version"] == "1.0.0"
    assert len(dataset["attractions"]) == 42
    ids = [record["id"] for record in dataset["attractions"]]
    assert len(ids) == len(set(ids))
    assert all(record.get("latitude") for record in dataset["attractions"])
    assert all(record.get("longitude") for record in dataset["attractions"])
    assert all("editorial_popularity" in record for record in dataset["attractions"])


def test_scores_are_bounded_sorted_and_explained():
    result = recommend(base_request(), weather=None, limit=6)
    rows = result["recommendations"]
    assert result["model"]["version"] == MODEL_VERSION
    assert result["model"]["type"].startswith("content-based")
    assert len(rows) == 6
    scores = [row["score"] for row in rows]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= score <= 100 for score in scores)
    assert set(rows[0]["components"]) == set(WEIGHTS)
    assert math.isclose(sum(WEIGHTS.values()), 1.0, rel_tol=1e-9)
    for row in rows:
        weighted = sum(component["contribution"] for component in row["components"].values())
        assert math.isclose(row["score"], round(weighted * 100, 1), abs_tol=0.05)
        assert row["reasons"]
        assert "not a live user rating" in " ".join(row["reasons"]).lower()


def test_interest_change_changes_ranking():
    nature = recommend(base_request(interests=["Nature"]), limit=5)["recommendations"]
    history = recommend(base_request(interests=["Historical Places"]), limit=5)["recommendations"]
    assert [row["id"] for row in nature] != [row["id"] for row in history]
    assert nature[0]["components"]["tag_overlap"]["raw"] >= 0.5
    assert history[0]["components"]["tag_overlap"]["raw"] >= 0.5


def test_rainy_weather_favours_indoor_stops():
    weather = {"available": True, "daily": [{"rain_chance": 90, "max": 27}]}
    result = recommend(base_request(interests=["Nature", "Culture"]), weather=weather, limit=20)
    rows = {row["id"]: row for row in result["recommendations"]}
    indoor = rows["coorg-namdroling"]["components"]["weather_fit"]["raw"]
    outdoor = rows["coorg-abbey-falls"]["components"]["weather_fit"]["raw"]
    assert indoor > outdoor


def test_tight_budget_penalises_expensive_stop():
    result = recommend(
        base_request(destination="Goa", interests=["Nature"], budget_inr=300, duration_days=2),
        limit=20,
    )
    rows = {row["id"]: row for row in result["recommendations"]}
    cheap = rows["goa-calangute"]["components"]["budget_fit"]["raw"]
    expensive = rows["goa-dudhsagar"]["components"]["budget_fit"]["raw"]
    assert cheap == 1.0
    assert expensive == 0.0


def test_unknown_destination_does_not_invent_places():
    result = recommend(base_request(destination="Atlantis"), limit=6)
    assert result["recommendations"] == []
    assert "does not invent" in result["note"]


def test_api_recommendations_endpoint(client):
    response = client.post(
        "/api/recommendations",
        json={
            "destination": "Mysuru",
            "interests": ["Historical Places"],
            "budget_inr": 8000,
            "duration_days": 2,
            "travel_type": "Family",
            "include_weather": False,
            "limit": 4,
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["model"]["version"] == MODEL_VERSION
    assert len(payload["recommendations"]) == 4
    assert payload["recommendations"][0]["score"] > 0


def test_offline_evaluation_runs_and_states_limitations():
    report = evaluate(limit=5)
    assert report["dataset_size"] == 42
    assert report["scenarios"] > 0
    assert report["mean_precision_at_k"] >= 0
    assert report["mean_ndcg_at_k"] >= 0
    assert "not a measure of real-world satisfaction" in report["limitation"]
