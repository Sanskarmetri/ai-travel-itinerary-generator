"""Protected n8n callbacks."""
from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Header, HTTPException

from .. import database, orchestrator, route_optimizer
from ..deps import require_internal_token
from ..models import N8nSaveRequest
from ..schemas.itinerary import validate_itinerary_plan

router = APIRouter(prefix="/api/n8n", tags=["n8n"])


@router.post("/itineraries")
def save_from_n8n(body: N8nSaveRequest, x_internal_token: Optional[str] = Header(None)):
    """Callback used by the n8n workflow. Requires the shared internal token."""
    require_internal_token(x_internal_token)
    request_id = body.request_id or database.new_id("req")
    trip_row = database.get_trip_by_request(request_id)
    if trip_row:
        payload = trip_row["request"]
    else:
        with database.connect() as conn:
            row = conn.execute(
                "SELECT payload FROM trip_requests WHERE id = ?", (request_id,)
            ).fetchone()
        payload = json.loads(row["payload"]) if row else {}
        database.save_request(payload, request_id, source="n8n")
    itinerary = orchestrator.normalize(body.itinerary, payload)
    route_optimizer.enrich_itinerary(itinerary, payload, body.places or [])
    try:
        itinerary = validate_itinerary_plan(itinerary)
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid structured itinerary: {type(exc).__name__}",
        ) from exc
    total = itinerary.get("budget_breakdown", {}).get("total", 0)
    record = {
        "id": itinerary.pop("id", None)
        or (trip_row["id"] if trip_row else database.new_id("it")),
        "request_id": request_id,
        "destination": itinerary.get("destination", payload.get("destination", "")),
        "starting_location": payload.get("starting_location", ""),
        "duration_days": payload.get("duration_days", 1),
        "travellers": payload.get("travellers", 1),
        "budget_inr": payload.get("budget_inr", 0),
        "estimated_total": total,
        "fits_budget": (itinerary.get("budget_verdict") or {}).get(
            "fits_budget", total <= float(payload.get("budget_inr", 0) or 0)
        ),
        "mode": body.mode,
        "ai_source": body.ai_source,
        "saved": bool(trip_row and trip_row["saved"]),
        "share_token": trip_row["share_token"] if trip_row else None,
        "itinerary": itinerary,
        "weather": body.weather or {},
        "places": body.places or [],
        "data_quality": body.data_quality or {},
        "warnings": body.warnings or [],
    }
    database.save_itinerary(record)
    database.log_event(request_id, "n8n_save", f"itinerary={record['id']}")
    return {"status": "saved", "id": record["id"]}


@router.post("/errors")
def log_workflow_error(payload: dict, x_internal_token: Optional[str] = Header(None)):
    require_internal_token(x_internal_token)
    database.log_event(
        payload.get("request_id"),
        "workflow_error",
        str(payload.get("error", "unknown"))[:2000],
    )
    return {"status": "logged"}
