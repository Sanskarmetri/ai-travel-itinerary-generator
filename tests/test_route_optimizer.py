"""Tests for coordinate enrichment and the transparent route heuristic."""
from __future__ import annotations

from app import mock_engine, route_optimizer


def coorg_payload():
    return {
        "starting_location": "Bengaluru",
        "destination": "Coorg",
        "travel_start_date": "2030-01-10",
        "duration_days": 2,
        "travellers": 2,
        "budget_inr": 9000,
        "travel_type": "Friends",
        "transportation": "Car",
        "interests": ["Nature", "Historical Places"],
        "accommodation": "Mid-range",
        "additional_requirements": "",
    }


def test_enrichment_attaches_known_coordinates_and_route():
    itinerary = mock_engine.build_itinerary(coorg_payload(), {})
    enriched = route_optimizer.enrich_itinerary(itinerary, coorg_payload(), [])
    activities = [a for day in enriched["daily_itinerary"] for a in day["activities"]]
    with_coords = [a for a in activities if a.get("latitude") is not None]
    assert with_coords
    assert enriched["destination_coordinates"]["latitude"] > 11
    assert enriched["route"]["available"] is True
    assert enriched["route"]["mode"] == "Car"
    assert "Haversine" in enriched["route"]["note"]
    assert enriched["route"]["total_distance_km"] >= 0


def test_route_heuristic_never_increases_distance_for_test_square():
    days = [
        {
            "day": 1,
            "activities": [
                {"place": "A", "latitude": 12.0, "longitude": 75.0},
                {"place": "B", "latitude": 12.2, "longitude": 75.0},
                {"place": "C", "latitude": 12.0, "longitude": 75.2},
                {"place": "D", "latitude": 12.2, "longitude": 75.2},
            ],
        }
    ]
    route = route_optimizer.build_route(days, "Coorg", "Car")
    day = route["days"][0]
    assert route["available"] is True
    assert day["optimized_distance_km"] <= day["original_distance_km"]
    assert day["savings_km"] >= 0
    assert day["original_indices"] == [0, 1, 2, 3]


def test_apply_order_preserves_non_coordinate_slots():
    itinerary = {
        "destination": "Coorg",
        "daily_itinerary": [
            {
                "day": 1,
                "activities": [
                    {"place": "Abbey Falls", "latitude": 12.4537, "longitude": 75.74},
                    {"place": "Local lunch break", "latitude": None, "longitude": None},
                    {"place": "Raja's Seat", "latitude": 12.4218, "longitude": 75.7397},
                    {"place": "Madikeri Fort", "latitude": 12.4204, "longitude": 75.7394},
                ],
            }
        ],
    }
    result = route_optimizer.apply_optimized_order(itinerary, coorg_payload(), [])
    assert result["daily_itinerary"][0]["activities"][1]["place"] == "Local lunch break"
    assert result["route"]["applied"] is True


def test_optimize_route_endpoint_persists_order(client, coorg_payload):
    trip = client.post("/api/itineraries/generate", json=coorg_payload).json()
    assert trip["itinerary"]["recommendations"]
    assert trip["itinerary"]["route"]["available"] is True
    response = client.post(f"/api/itineraries/{trip['id']}/optimize-route")
    assert response.status_code == 200
    payload = response.json()
    assert payload["route"]["applied"] is True
    assert payload["trip"]["data_quality"]["route"]["applied"] is True
