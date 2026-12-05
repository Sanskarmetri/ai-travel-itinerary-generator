"""Itinerary generation, ownership-aware CRUD, sharing, PDF, email, assistant."""
from __future__ import annotations

import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from .. import database, emailer, gemini, orchestrator, route_optimizer
from ..config import settings
from ..deps import accessible_trip, optional_user
from ..models import AssistantQuestion, EmailRequest, ReplanRequest, TripRequest, as_dict
from ..pdf import build_pdf
from ..prompts import build_assistant_prompt
from ..validation import validate_trip_context

router = APIRouter(prefix="/api", tags=["itineraries"])


@router.post("/itineraries/generate")
def generate(payload: TripRequest, user: Optional[dict] = Depends(optional_user)):
    data = as_dict(payload)
    problems = validate_trip_context(data)
    if problems:
        raise HTTPException(status_code=422, detail={"message": "Trip validation failed", "errors": problems})
    trip = orchestrator.generate(data, user_id=(user or {}).get("id"))
    if data.get("email") and emailer.configured():
        try:
            emailer.send_itinerary(trip, data["email"])
        except Exception as exc:
            trip["warnings"].append(
                f"Email could not be sent ({type(exc).__name__}: {str(exc)[:120]})."
            )
            database.save_itinerary(trip)
    elif data.get("email"):
        trip["warnings"].append(
            "Email delivery requested but SMTP is not configured. Set SMTP_* variables to enable it."
        )
        database.save_itinerary(trip)
    return trip


@router.get("/itineraries")
def list_trips(user: Optional[dict] = Depends(optional_user)):
    return database.list_trips(user_id=(user or {}).get("id"))


@router.get("/itineraries/{trip_id}")
def get_trip(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    return accessible_trip(trip_id, user)


@router.post("/itineraries/{trip_id}/save")
def toggle_saved(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    accessible_trip(trip_id, user)
    saved = database.toggle_saved(trip_id)
    if saved is None:
        raise HTTPException(status_code=404, detail="Itinerary not found")
    return {"saved": saved}


@router.post("/itineraries/{trip_id}/optimize-route")
def optimize_route(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    """Apply the transparent nearest-neighbour route heuristic.

    This is a genuine deterministic reordering of coordinate-bearing stops.
    It does not claim live traffic or actual road routing.
    """
    trip = accessible_trip(trip_id, user)
    itinerary = trip.get("itinerary") or {}
    request_payload = trip.get("request") or {}
    route_optimizer.apply_optimized_order(
        itinerary,
        request_payload,
        trip.get("places") or [],
    )
    route = itinerary.get("route") or {}
    if not route.get("available"):
        raise HTTPException(status_code=422, detail=route.get("note") or "No route could be estimated")
    trip["itinerary"] = itinerary
    quality = trip.get("data_quality") or {}
    quality["route"] = {
        "available": True,
        "method": route.get("method"),
        "distance_km": route.get("total_distance_km"),
        "estimated_minutes": route.get("estimated_minutes"),
        "applied": True,
    }
    trip["data_quality"] = quality
    database.save_itinerary(trip)
    updated = database.get_trip(trip_id)
    return {"trip": updated, "route": route}


@router.post("/itineraries/{trip_id}/replan")
def replan_trip(
    trip_id: str,
    body: ReplanRequest,
    user: Optional[dict] = Depends(optional_user),
):
    """Create a revised itinerary from an existing trip.

    The original record is preserved. The returned trip is a new itinerary with
    the requested changes applied to the stored request before regeneration.
    """
    original = accessible_trip(trip_id, user)
    base_request = dict(original.get("request") or {})
    changes = body.model_dump(exclude_none=True)
    additional = str(changes.pop("additional_requirements", "") or "").strip()
    base_request.update(changes)
    # Replanning must not silently resend an email to the previous recipient.
    base_request.pop("email", None)
    if additional:
        previous = str(base_request.get("additional_requirements") or "").strip()
        base_request["additional_requirements"] = f"{previous} Revision request: {additional}".strip()
    problems = validate_trip_context(base_request)
    if problems:
        raise HTTPException(
            status_code=422,
            detail={"message": "Revised trip validation failed", "errors": problems},
        )
    revised = orchestrator.generate(
        base_request,
        user_id=(user or {}).get("id") or original.get("user_id"),
    )
    revised.setdefault("itinerary", {})["replanned_from"] = trip_id
    revised["itinerary"]["replan_changes"] = changes | (
        {"additional_requirements": additional} if additional else {}
    )
    database.save_itinerary(revised)
    return revised


@router.get("/itineraries/{trip_id}/pdf")
def download_pdf(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    trip = accessible_trip(trip_id, user)
    return Response(
        content=build_pdf(trip),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="itinerary-{trip_id}.pdf"'},
    )


@router.post("/itineraries/{trip_id}/email")
def email_itinerary(
    trip_id: str,
    body: EmailRequest,
    user: Optional[dict] = Depends(optional_user),
):
    trip = accessible_trip(trip_id, user)
    try:
        return {"message": emailer.send_itinerary(trip, body.email)}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Email failed: {type(exc).__name__}: {str(exc)[:180]}",
        ) from exc


@router.post("/itineraries/{trip_id}/share")
def share(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    trip = accessible_trip(trip_id, user)
    token = trip.get("share_token") or secrets.token_urlsafe(10)
    database.set_share_token(trip_id, token)
    return {"share_token": token, "url": f"/shared/{token}"}


@router.get("/shared/{token}")
def shared_trip(token: str):
    trip = database.get_shared(token)
    if not trip:
        raise HTTPException(status_code=404, detail="Shared itinerary not found or link expired")
    # A share token grants read access to the plan, not the owner's account id or
    # the recipient email stored in the original request.
    trip = dict(trip)
    trip.pop("user_id", None)
    trip.pop("share_token", None)
    request_payload = dict(trip.get("request") or {})
    request_payload.pop("email", None)
    trip["request"] = request_payload
    return trip


def local_assistant_answer(question: str, trip: dict) -> str:
    text = question.lower()
    it, req = trip.get("itinerary", {}), trip.get("request", {})
    breakdown = it.get("budget_breakdown", {})
    verdict = it.get("budget_verdict", {})
    if any(k in text for k in ("budget", "cost", "price", "expensive", "money")):
        return (
            f"My estimated total is about {breakdown.get('total')} INR against your {int(float(req.get('budget_inr') or 0))} INR budget. "
            f"{verdict.get('message', '')} Breakdown: transport {breakdown.get('transport')}, stay {breakdown.get('accommodation')}, "
            f"food {breakdown.get('food')}, activities {breakdown.get('activities')}, misc {breakdown.get('miscellaneous')} INR. "
            "These are estimates; confirm current prices before booking."
        )
    if any(k in text for k in ("food", "eat", "restaurant", "dish")):
        return (
            "Suggested local food: "
            + ", ".join(it.get("food_recommendations") or ["local cuisine"])
            + ". These are dish/style suggestions, not confirmed restaurants."
        )
    if any(k in text for k in ("hotel", "stay", "accommodation", "room")):
        return (
            "Stay guidance: "
            + " ".join(it.get("accommodation_suggestions") or ["choose accommodation near the main area"])
            + " I have not checked live availability."
        )
    if any(k in text for k in ("weather", "rain", "temperature")):
        weather = trip.get("weather") or {}
        if weather.get("available"):
            return (
                f"Weather from Open-Meteo: {weather.get('summary')} around {weather.get('temperature_2m')}°C "
                f"at {weather.get('location')}. Check the forecast again closer to departure."
            )
        return "No verified weather data was retrieved for this trip, so I cannot confirm conditions."
    if any(k in text for k in ("pack", "carry", "bring")):
        return "Pack: " + ", ".join(it.get("packing_suggestions") or ["comfortable shoes", "water bottle"]) + "."
    if any(k in text for k in ("alternative", "rainy", "backup", "indoor")):
        return "Alternatives: " + "; ".join(it.get("alternative_activities") or ["local markets", "free viewpoints"]) + "."
    if any(k in text for k in ("time", "schedule", "day", "plan", "itinerary")):
        days = it.get("daily_itinerary") or []
        return (
            f"The plan has {len(days)} days with "
            f"{', '.join(str(len(d.get('activities', []))) for d in days)} activities per day. "
            "Timings are estimates and include local travel gaps."
        )
    return (
        (it.get("overview") or "")[:400]
        + " Ask me about budget, food, stay, weather, packing, timings or alternatives."
    )


@router.post("/itineraries/{trip_id}/assistant")
def ask_assistant(
    trip_id: str,
    body: AssistantQuestion,
    user: Optional[dict] = Depends(optional_user),
):
    trip = accessible_trip(trip_id, user)
    database.save_message(trip_id, "user", body.question)
    answer, source = None, "local_context"
    if settings.gemini_api_key:
        try:
            answer = gemini.answer_question(body.question, build_assistant_prompt(body.question, trip))
            source = "gemini"
        except Exception as exc:
            answer = f"Gemini was unavailable ({type(exc).__name__}). Using local context instead. "
    answer = (answer or "") + local_assistant_answer(body.question, trip) if source == "local_context" else answer
    database.save_message(trip_id, "assistant", answer)
    return {"answer": answer, "source": source, "history": database.messages_for(trip_id)}
