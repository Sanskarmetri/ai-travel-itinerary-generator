"""Generation pipeline with honest fallbacks: n8n → Gemini → local mock."""
from __future__ import annotations

import httpx

from . import database, gemini, mock_engine, places as places_api, weather as weather_api
from .config import settings
from .ml.recommender import MODEL_VERSION, recommend
from .optimizer import optimize_budget
from .prompts import build_user_prompt
from .route_optimizer import enrich_itinerary
from .schemas.itinerary import validate_itinerary_plan
from .validation import timestamp

REQUIRED_LIST_FIELDS = ("travel_tips", "packing_suggestions", "alternative_activities")


def normalize(itinerary: dict, request: dict) -> dict:
    """Coerce any accepted AI output into the documented response shape."""
    data = dict(itinerary or {})
    data["destination"] = str(data.get("destination") or request.get("destination"))
    data["starting_location"] = str(data.get("starting_location") or request.get("starting_location"))
    try:
        data["duration"] = int(data.get("duration") or request.get("duration_days") or 1)
    except (ValueError, TypeError):
        data["duration"] = int(request.get("duration_days") or 1)
    data["overview"] = str(data.get("overview") or "AI-generated itinerary. Verify all prices and timings before travelling.")
    days = []
    for i, day in enumerate(data.get("daily_itinerary") or [], start=1):
        if not isinstance(day, dict):
            continue
        activities = []
        for activity in day.get("activities") or []:
            if not isinstance(activity, dict):
                continue
            try:
                cost = int(float(activity.get("estimated_cost") or 0))
            except (ValueError, TypeError):
                cost = 0
            activities.append({
                "time": str(activity.get("time") or "Flexible"),
                "place": str(activity.get("place") or "Local area"),
                "description": str(activity.get("description") or ""),
                "estimated_cost": max(0, cost),
                "travel_duration": str(activity.get("travel_duration") or "Confirm locally"),
            })
        days.append({"day": int(day.get("day") or i), "title": str(day.get("title") or f"Day {i}"), "activities": activities})
    if not days:
        # n8n callbacks may contain a partial plan; keep the response structurally valid.
        for index in range(1, data["duration"] + 1):
            days.append({
                "day": index,
                "title": f"Day {index} in {data['destination']}",
                "activities": [{
                    "time": "09:00",
                    "place": data["destination"],
                    "description": "Local exploration (AI estimate; confirm details locally).",
                    "estimated_cost": 0,
                    "travel_duration": "Confirm locally",
                }],
            })
    data["daily_itinerary"] = days
    breakdown = data.get("budget_breakdown") or {}
    if not isinstance(breakdown, dict):
        breakdown = {}
    for key in ("transport", "accommodation", "food", "activities", "miscellaneous"):
        try:
            breakdown[key] = int(float(breakdown.get(key) or 0))
        except (ValueError, TypeError):
            breakdown[key] = 0
    data["budget_breakdown"] = breakdown
    for key in REQUIRED_LIST_FIELDS:
        value = data.get(key)
        data[key] = [str(v) for v in value] if isinstance(value, list) else []
    for key in ("food_recommendations", "accommodation_suggestions", "places_to_visit"):
        value = data.get(key)
        if not isinstance(value, list):
            data[key] = []
    if not data["places_to_visit"]:
        data["places_to_visit"] = [a["place"] for d in days for a in d["activities"] if a["place"] not in ("Local lunch break", "Evening viewpoint / relaxed walk")]
    data.setdefault("cost_disclaimer", "All costs are estimates. Prices, availability and opening hours are not verified.")
    return data


def _attach_recommendations(itinerary: dict, payload: dict, weather_data: dict) -> dict:
    """Attach deterministic, explainable ML recommendations without blocking generation."""
    try:
        result = recommend(payload, weather_data, limit=6)
        itinerary["recommendations"] = result.get("recommendations") or []
        itinerary["recommendation_model"] = result.get("model") or {"version": MODEL_VERSION}
        itinerary["recommendation_note"] = result.get("note") or result.get("disclaimer")
        return result
    except Exception as exc:
        itinerary["recommendations"] = []
        itinerary["recommendation_model"] = {"version": MODEL_VERSION}
        itinerary["recommendation_note"] = (
            f"Recommendation engine unavailable ({type(exc).__name__}); "
            "no recommendations were generated."
        )
        return {"recommendations": [], "note": itinerary["recommendation_note"]}


def _n8n_generate(payload: dict, request_id: str) -> tuple[dict | None, dict, list, list, str, str, dict]:
    warnings: list[str] = []
    weather_data = weather_api.get_weather(payload["destination"], int(payload["duration_days"]), str(payload.get("travel_start_date")))
    places_data, places_quality = places_api.get_places(payload["destination"])
    try:
        response = httpx.post(
            settings.n8n_webhook_url,
            json={**payload, "request_id": request_id, "send_email": bool(payload.get("email"))},
            timeout=settings.n8n_timeout,
            follow_redirects=True,
        )
        if response.status_code != 200:
            raise RuntimeError(f"HTTP {response.status_code}: {response.text[:160]}")
        result = response.json()
        if not isinstance(result, dict):
            raise RuntimeError("webhook did not return a JSON object")
        itinerary = normalize(result.get("itinerary", result), payload)
        if not itinerary.get("daily_itinerary"):
            raise RuntimeError("webhook response had no itinerary")
        return (
            itinerary,
            result.get("weather") or weather_data,
            result.get("places") if isinstance(result.get("places"), list) else places_data,
            result.get("warnings") or [],
            "n8n",
            str(result.get("ai_source", "gemini")),
            result.get("data_quality") or {
                "weather": "live" if weather_data.get("available") else "unavailable",
                "places": "live" if places_quality.get("available") else "unavailable",
            },
        )
    except Exception as exc:
        warnings.append(f"n8n webhook unavailable or invalid ({type(exc).__name__}: {str(exc)[:160]}); used local fallback.")
        database.log_event(request_id, "n8n_fallback", str(exc))
        return None, weather_data, places_data, warnings, "", "", {}


def generate(payload: dict, user_id: str | None = None) -> dict:
    request_id = database.save_request(payload, payload.get("request_id"))
    warnings: list[str] = []
    weather_data = weather_api.get_weather(payload["destination"], int(payload["duration_days"]), str(payload.get("travel_start_date")))
    places_data, places_quality = places_api.get_places(payload["destination"])

    mode, ai_source = "mock", "local_mock"
    data_quality = {
        "weather": "live" if weather_data.get("available") else "unavailable",
        "places": "live" if places_quality.get("available") else "unavailable",
    }

    if settings.n8n_webhook_url:
        result = _n8n_generate(payload, request_id)
        if result[0] is not None:
            itinerary, w, p, n8n_warnings, mode, ai_source, quality = result
            warnings.extend(n8n_warnings)
            weather_data, places_data, data_quality = w, p, quality or data_quality
        else:
            warnings = list(result[3])
            if settings.gemini_api_key:
                try:
                    itinerary = normalize(gemini.generate_itinerary(build_user_prompt(payload, weather_data, places_data)), payload)
                    mode, ai_source = "gemini", "gemini"
                except Exception as exc:
                    warnings.append(f"Gemini API unavailable ({type(exc).__name__}: {str(exc)[:160]}); used local fallback.")
                    itinerary = mock_engine.build_itinerary(payload, weather_data)
            else:
                itinerary = mock_engine.build_itinerary(payload, weather_data)
    elif settings.gemini_api_key:
        try:
            itinerary = normalize(gemini.generate_itinerary(build_user_prompt(payload, weather_data, places_data)), payload)
            mode, ai_source = "gemini", "gemini"
        except Exception as exc:
            warnings.append(f"Gemini API unavailable ({type(exc).__name__}: {str(exc)[:160]}); used local fallback.")
            itinerary = mock_engine.build_itinerary(payload, weather_data)
    else:
        itinerary = mock_engine.build_itinerary(payload, weather_data)

    itinerary = optimize_budget(itinerary, payload)
    recommendation_result = _attach_recommendations(itinerary, payload, weather_data)
    enrich_itinerary(itinerary, payload, places_data)
    try:
        itinerary = validate_itinerary_plan(itinerary)
    except Exception as exc:
        warnings.append(
            f"Generated plan failed structured validation ({type(exc).__name__}); "
            "using the transparent local estimate instead."
        )
        mode, ai_source = "mock", "local_mock"
        itinerary = optimize_budget(mock_engine.build_itinerary(payload, weather_data), payload)
        recommendation_result = _attach_recommendations(itinerary, payload, weather_data)
        enrich_itinerary(itinerary, payload, places_data)
        itinerary = validate_itinerary_plan(itinerary)

    if not weather_data.get("available"):
        warnings.append(weather_data.get("note", "Weather data unavailable; no weather conditions were assumed."))
    if not places_quality.get("available") and mode != "n8n":
        warnings.append(places_quality.get("note", "Google Places data unavailable; place suggestions are not API-verified."))

    ai_usage = itinerary.get("ai_usage") if isinstance(itinerary.get("ai_usage"), dict) else None
    recommendations = itinerary.get("recommendations") or []
    route = itinerary.get("route") or {}
    data_quality.update(
        {
            "places_source": places_quality.get("source"),
            "places_cache": places_quality.get("cache"),
            "places_categories": places_quality.get("categories") or [],
            "ai_usage": ai_usage,
            "ml_recommendations": {
                "available": bool(recommendations),
                "count": len(recommendations),
                "model_version": (itinerary.get("recommendation_model") or {}).get("version", MODEL_VERSION),
                "note": itinerary.get("recommendation_note"),
                "type": "content-based ranking; not trained on user behaviour",
            },
            "route": {
                "available": bool(route.get("available")),
                "method": route.get("method"),
                "distance_km": route.get("total_distance_km"),
                "estimated_minutes": route.get("estimated_minutes"),
                "applied": bool(route.get("applied")),
            },
        }
    )

    breakdown = itinerary["budget_breakdown"]
    incoming_id = itinerary.pop("id", None)
    # The n8n workflow calls /api/n8n/itineraries before it responds. Reuse that
    # row instead of creating a second itinerary for the same request.
    callback_row = database.get_trip_by_request(request_id) if mode == "n8n" else None
    record = {
        "id": (callback_row["id"] if callback_row else incoming_id) or database.new_id("it"),
        "request_id": request_id,
        "user_id": user_id or (callback_row or {}).get("user_id"),
        "destination": itinerary["destination"],
        "starting_location": payload["starting_location"],
        "duration_days": payload["duration_days"],
        "travellers": payload["travellers"],
        "budget_inr": payload["budget_inr"],
        "estimated_total": breakdown.get("total", 0),
        "fits_budget": itinerary["budget_verdict"]["fits_budget"],
        "mode": mode,
        "ai_source": ai_source,
        "saved": bool(callback_row and callback_row["saved"]),
        "share_token": callback_row["share_token"] if callback_row else None,
        "itinerary": itinerary,
        "weather": weather_data,
        "places": places_data,
        "data_quality": data_quality,
        "warnings": warnings,
    }
    database.save_itinerary(record)
    database.log_event(request_id, "generation_complete", f"mode={mode}, total={record['estimated_total']}, fits={record['fits_budget']}")
    return database.get_trip(record["id"]) or record
