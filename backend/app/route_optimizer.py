"""Coordinate enrichment and transparent route estimation.

Important honesty boundary: this is **not** a live routing engine. Distances are
Haversine straight-line distances multiplied by a documented road factor. There
is no traffic, road closure, turn-by-turn, or public-transport timetable data.
The output is labelled accordingly.
"""
from __future__ import annotations

import math
from typing import Iterable

from .ml.recommender import destination_center, find_attraction

ROAD_FACTOR = 1.25
LOCAL_SPEEDS_KMH = {"Bike": 28.0, "Car": 32.0, "Bus": 24.0, "Walk": 4.5}
LEG_BUFFER_MINUTES = 6.0
ROUTE_NOTE = (
    "Estimated from straight-line Haversine distances multiplied by a 1.25 road "
    "factor. No live traffic, road closures, turn-by-turn directions, or public "
    "transport timetables are used."
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def _effective_mode(mode: str | None) -> tuple[str, str]:
    value = (mode or "Car").strip().title()
    if value in LOCAL_SPEEDS_KMH:
        return value, ""
    return "Car", (
        f"Trip transport '{mode}' is not used for local legs; local estimates assume a car."
    )


def _leg_km(a: dict, b: dict) -> float:
    return haversine_km(
        float(a["latitude"]), float(a["longitude"]),
        float(b["latitude"]), float(b["longitude"]),
    ) * ROAD_FACTOR


def _minutes(distance_km: float, mode: str) -> float:
    speed = LOCAL_SPEEDS_KMH.get(mode, LOCAL_SPEEDS_KMH["Car"])
    return (distance_km / speed) * 60.0 + LEG_BUFFER_MINUTES


def _coord(activity: dict) -> tuple[float, float] | None:
    try:
        lat = float(activity.get("latitude"))
        lon = float(activity.get("longitude"))
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def enrich_itinerary(
    itinerary: dict,
    payload: dict,
    places_data: Iterable[dict] | None = None,
) -> dict:
    """Attach coordinates from live Places results or the curated dataset.

    Unknown activity names are left without coordinates rather than being
    assigned a fabricated marker. Non-coordinate activities (for example a
    lunch break) remain in their original slots.
    """
    destination = itinerary.get("destination") or payload.get("destination") or ""
    center = destination_center(destination)
    if center:
        itinerary["destination_coordinates"] = {
            "latitude": round(center[0], 6),
            "longitude": round(center[1], 6),
        }

    live_places = [p for p in (places_data or []) if p.get("name") and p.get("latitude") is not None]
    for day in itinerary.get("daily_itinerary") or []:
        for activity in day.get("activities") or []:
            if _coord(activity):
                continue
            place_name = str(activity.get("place") or "")
            if not place_name:
                continue
            live_match = None
            wanted = place_name.strip().lower()
            for place in live_places:
                candidate = str(place.get("name") or "").strip().lower()
                if candidate and (candidate == wanted or candidate in wanted or wanted in candidate):
                    live_match = place
                    break
            if live_match:
                activity["latitude"] = live_match.get("latitude")
                activity["longitude"] = live_match.get("longitude")
                activity["place_id"] = live_match.get("place_id")
                activity["rating"] = live_match.get("rating")
                activity["opening_hours"] = live_match.get("opening_hours")
                activity["source"] = "Google Places API (live)"
                continue
            curated = find_attraction(destination, place_name)
            if curated:
                activity["latitude"] = curated.get("latitude")
                activity["longitude"] = curated.get("longitude")
                activity["curated_place_id"] = curated.get("id")
                activity["coordinate_source"] = (
                    "Wanderly curated dataset (approximate coordinates; verify before navigation)"
                )

    itinerary["route"] = build_route(
        itinerary.get("daily_itinerary") or [],
        destination,
        payload.get("transportation"),
    )
    return itinerary


def _nearest_neighbour(stops: list[tuple[int, dict]]) -> list[int]:
    if len(stops) <= 2:
        return [index for index, _ in stops]
    remaining = list(stops)
    first = remaining.pop(0)
    ordered = [first]
    while remaining:
        current = ordered[-1]
        nearest = min(
            remaining,
            key=lambda item: _leg_km(current[1], item[1]),
        )
        ordered.append(nearest)
        remaining.remove(nearest)
    return [index for index, _ in ordered]


def build_route(days: list[dict], destination: str, mode: str | None = None) -> dict:
    effective_mode, mode_note = _effective_mode(mode)
    day_routes = []
    total_original = 0.0
    total_optimized = 0.0
    total_optimized_minutes = 0.0
    has_any_coordinate = False

    for day in days:
        stops: list[tuple[int, dict]] = []
        for index, activity in enumerate(day.get("activities") or []):
            if _coord(activity):
                stops.append((index, activity))
        if not stops:
            continue
        has_any_coordinate = True
        original_indices = [index for index, _ in stops]
        optimized_indices = _nearest_neighbour(stops)
        original_km = 0.0
        optimized_km = 0.0
        for left, right in zip(stops, stops[1:]):
            original_km += _leg_km(left[1], right[1])
        by_index = {index: activity for index, activity in stops}
        for left_index, right_index in zip(optimized_indices, optimized_indices[1:]):
            optimized_km += _leg_km(by_index[left_index], by_index[right_index])
        minutes = _minutes(optimized_km, effective_mode) if len(stops) > 1 else 0.0
        total_original += original_km
        total_optimized += optimized_km
        total_optimized_minutes += minutes
        day_routes.append(
            {
                "day": day.get("day"),
                "stop_count": len(stops),
                "original_indices": original_indices,
                "optimized_indices": optimized_indices,
                "original_order": [by_index[index].get("place") for index in original_indices],
                "optimized_order": [by_index[index].get("place") for index in optimized_indices],
                "original_distance_km": round(original_km, 2),
                "optimized_distance_km": round(optimized_km, 2),
                "savings_km": round(max(0.0, original_km - optimized_km), 2),
                "estimated_minutes": round(minutes, 0),
            }
        )

    if not has_any_coordinate:
        return {
            "available": False,
            "method": "none",
            "mode": effective_mode,
            "days": [],
            "total_distance_km": 0,
            "estimated_minutes": 0,
            "note": (
                "No activity coordinates were available, so no route was estimated. "
                "Configure Google Places or use a curated destination to enable the map."
            ),
        }

    return {
        "available": True,
        "method": "nearest-neighbour heuristic over Haversine distances",
        "mode": effective_mode,
        "mode_note": mode_note,
        "days": day_routes,
        "total_distance_km": round(total_optimized, 2),
        "original_total_distance_km": round(total_original, 2),
        "savings_km": round(max(0.0, total_original - total_optimized), 2),
        "estimated_minutes": round(total_optimized_minutes, 0),
        "applied": False,
        "note": ROUTE_NOTE,
    }


def apply_optimized_order(itinerary: dict, payload: dict, places_data: Iterable[dict] | None = None) -> dict:
    """Apply the heuristic order to coordinate-bearing activities and persist it in the payload.

    Non-coordinate activities (meals, flexible breaks) stay in their original
    slots. The route is then rebuilt so the returned distances reflect the
    itinerary as actually displayed.
    """
    enrich_itinerary(itinerary, payload, places_data)
    route = itinerary.get("route") or {}
    previous_route = dict(route)
    if route.get("available"):
        for day_route in route.get("days") or []:
            day = next(
                (d for d in itinerary.get("daily_itinerary") or [] if d.get("day") == day_route.get("day")),
                None,
            )
            if not day:
                continue
            activities = day.get("activities") or []
            slots = [index for index in day_route.get("original_indices") or [] if index < len(activities)]
            ordered = [index for index in day_route.get("optimized_indices") or [] if index < len(activities)]
            reordered = [activities[index] for index in ordered]
            for slot, activity in zip(slots, reordered):
                activities[slot] = activity
        itinerary["route"] = build_route(
            itinerary.get("daily_itinerary") or [],
            itinerary.get("destination") or payload.get("destination") or "",
            payload.get("transportation"),
        )
        itinerary["route"]["applied"] = True
        itinerary["route"]["previous_optimized_distance_km"] = previous_route.get("total_distance_km")
        itinerary["route"]["applied_savings_km"] = previous_route.get("savings_km")
    return itinerary
