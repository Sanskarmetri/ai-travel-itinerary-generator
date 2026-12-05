"""FastAPI application: REST API, orchestration, storage, export and sharing."""
from __future__ import annotations

import json
import secrets
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import ValidationError

from . import auth, database, emailer, gemini, orchestrator, route_optimizer, weather as weather_api
from .config import settings
from .ml.recommender import recommend
from .models import AssistantQuestion, EmailRequest, LoginRequest, N8nSaveRequest, RegisterRequest, TripRequest, as_dict
from .pdf import build_pdf
from .prompts import build_assistant_prompt
from .schemas.itinerary import validate_itinerary_plan
from .schemas.recommendation import RecommendationRequest
from .validation import validate_trip_context


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.init_db()
    yield


app = FastAPI(
    title="AI Travel Companion 2.0 API",
    version=settings.api_version,
    description="Validated trip planning, recommendations, weather, places, budget, PDF and n8n orchestration.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Internal-Token", "Authorization"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Add low-risk hardening headers without changing API behaviour."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


bearer_scheme = HTTPBearer(auto_error=False)


def optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[dict]:
    """Resolve an optional Bearer token.

    Anonymous access remains available for the local single-user demo. A token
    that is present but invalid or expired is rejected instead of silently
    downgrading to anonymous access.
    """
    if credentials is None:
        return None
    payload = auth.decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    user = database.get_user(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


def require_user(user: Optional[dict] = Depends(optional_user)) -> dict:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def accessible_trip(trip_id: str, user: Optional[dict]) -> dict:
    """Load a trip and enforce ownership for account-owned itineraries."""
    trip = database.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Itinerary not found")
    owner = trip.get("user_id")
    if owner and (not user or user.get("id") != owner):
        # Do not reveal whether another account owns this id.
        raise HTTPException(status_code=404, detail="Itinerary not found")
    return trip


def require_internal_token(token: Optional[str]) -> None:
    """Fail closed for n8n callbacks. No default shared secret is accepted."""
    expected = settings.internal_api_token
    if not expected or not token or not secrets.compare_digest(str(token), str(expected)):
        raise HTTPException(status_code=401, detail="Invalid or missing internal token")


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        loc = ".".join(str(part) for part in error.get("loc", []) if part not in ("body", "query", "path"))
        errors.append(f"{loc}: {error.get('msg', 'invalid value')}" if loc else error.get("msg", "invalid value"))
    return JSONResponse(status_code=422, content={"detail": "Invalid trip data", "errors": errors})


@app.exception_handler(ValidationError)
async def pydantic_handler(_: Request, exc: ValidationError):
    return JSONResponse(status_code=422, content={"detail": "Invalid data", "errors": [e["msg"] for e in exc.errors()]})


@app.get("/api/health")
def health():
    # Do not disclose the absolute filesystem path or credentials.
    return {
        "status": "ok",
        "version": settings.api_version,
        "database": "sqlite",
        "mode": settings.active_mode,
    }


@app.get("/api/config")
def public_config():
    return settings.public_config()


def _auth_response(user: dict) -> dict:
    return {"token": auth.create_access_token(user["id"]), "user": auth.public_user(user)}


@app.post("/api/auth/register")
def register(body: RegisterRequest):
    if not settings.auth_enabled:
        raise HTTPException(status_code=503, detail="Authentication is not configured. Set AUTH_SECRET to enable accounts.")
    if database.get_user_by_email(body.email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    try:
        user = database.create_user(body.email, body.name, auth.hash_password(body.password))
    except Exception as exc:
        # The UNIQUE constraint is the final race-condition guard.
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(status_code=409, detail="An account with this email already exists") from exc
        raise
    return _auth_response(user)


@app.post("/api/auth/login")
def login(body: LoginRequest):
    if not settings.auth_enabled:
        raise HTTPException(status_code=503, detail="Authentication is not configured. Set AUTH_SECRET to enable accounts.")
    user = database.get_user_by_email(body.email)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return _auth_response(user)


@app.get("/api/auth/me")
def me(user: dict = Depends(require_user)):
    return auth.public_user(user)


@app.post("/api/recommendations")
def recommendations(body: RecommendationRequest):
    """Standalone explainable recommendations.

    This endpoint is independent of itinerary generation and can be tested
    directly. It uses the same deterministic ranker embedded in generated trips.
    """
    payload = body.model_dump()
    weather_data = None
    if body.include_weather:
        weather_data = weather_api.get_weather(
            body.destination, body.duration_days, None
        )
    return recommend(payload, weather_data, limit=body.limit)


@app.post("/api/itineraries/generate")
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
            trip["warnings"].append(f"Email could not be sent ({type(exc).__name__}: {str(exc)[:120]}).")
            database.save_itinerary({**trip, "itinerary": trip["itinerary"]})
    elif data.get("email"):
        trip["warnings"].append("Email delivery requested but SMTP is not configured. Set SMTP_* variables to enable it.")
        database.save_itinerary(trip)
    return trip


@app.get("/api/itineraries")
def list_trips(user: Optional[dict] = Depends(optional_user)):
    return database.list_trips(user_id=(user or {}).get("id"))


@app.get("/api/itineraries/{trip_id}")
def get_trip(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    return accessible_trip(trip_id, user)


@app.post("/api/itineraries/{trip_id}/save")
def toggle_saved(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    accessible_trip(trip_id, user)
    saved = database.toggle_saved(trip_id)
    if saved is None:
        raise HTTPException(status_code=404, detail="Itinerary not found")
    return {"saved": saved}


@app.post("/api/itineraries/{trip_id}/optimize-route")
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


@app.get("/api/itineraries/{trip_id}/pdf")
def download_pdf(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    trip = accessible_trip(trip_id, user)
    return Response(
        content=build_pdf(trip),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="itinerary-{trip_id}.pdf"'},
    )


@app.post("/api/itineraries/{trip_id}/email")
def email_itinerary(trip_id: str, body: EmailRequest, user: Optional[dict] = Depends(optional_user)):
    trip = accessible_trip(trip_id, user)
    try:
        return {"message": emailer.send_itinerary(trip, body.email)}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Email failed: {type(exc).__name__}: {str(exc)[:180]}") from exc


@app.post("/api/itineraries/{trip_id}/share")
def share(trip_id: str, user: Optional[dict] = Depends(optional_user)):
    trip = accessible_trip(trip_id, user)
    token = trip.get("share_token") or secrets.token_urlsafe(10)
    database.set_share_token(trip_id, token)
    return {"share_token": token, "url": f"/shared/{token}"}


@app.get("/api/shared/{token}")
def shared_trip(token: str):
    trip = database.get_shared(token)
    if not trip:
        raise HTTPException(status_code=404, detail="Shared itinerary not found or link expired")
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
        return "Suggested local food: " + ", ".join(it.get("food_recommendations") or ["local cuisine"]) + ". These are dish/style suggestions, not confirmed restaurants."
    if any(k in text for k in ("hotel", "stay", "accommodation", "room")):
        return "Stay guidance: " + " ".join(it.get("accommodation_suggestions") or ["choose accommodation near the main area"] ) + " I have not checked live availability."
    if any(k in text for k in ("weather", "rain", "temperature")):
        weather = trip.get("weather") or {}
        if weather.get("available"):
            return f"Weather from Open-Meteo: {weather.get('summary')} around {weather.get('temperature_2m')}°C at {weather.get('location')}. Check the forecast again closer to departure."
        return "No verified weather data was retrieved for this trip, so I cannot confirm conditions."
    if any(k in text for k in ("pack", "carry", "bring")):
        return "Pack: " + ", ".join(it.get("packing_suggestions") or ["comfortable shoes", "water bottle"]) + "."
    if any(k in text for k in ("alternative", "rainy", "backup", "indoor")):
        return "Alternatives: " + "; ".join(it.get("alternative_activities") or ["local markets", "free viewpoints"]) + "."
    if any(k in text for k in ("time", "schedule", "day", "plan", "itinerary")):
        days = it.get("daily_itinerary") or []
        return f"The plan has {len(days)} days with {', '.join(str(len(d.get('activities', []))) for d in days)} activities per day. Timings are estimates and include local travel gaps."
    return (it.get("overview") or "")[:400] + " Ask me about budget, food, stay, weather, packing, timings or alternatives."


@app.post("/api/itineraries/{trip_id}/assistant")
def ask_assistant(trip_id: str, body: AssistantQuestion, user: Optional[dict] = Depends(optional_user)):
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


@app.post("/api/n8n/itineraries")
def save_from_n8n(body: N8nSaveRequest, x_internal_token: Optional[str] = Header(None)):
    """Callback used by the n8n workflow. Requires the shared internal token."""
    require_internal_token(x_internal_token)
    request_id = body.request_id or database.new_id("req")
    trip_row = database.get_trip_by_request(request_id)
    if trip_row:
        payload = trip_row["request"]
    else:
        with database.connect() as conn:
            row = conn.execute("SELECT payload FROM trip_requests WHERE id = ?", (request_id,)).fetchone()
        payload = json.loads(row["payload"]) if row else {}
        database.save_request(payload, request_id, source="n8n")
    itinerary = orchestrator.normalize(body.itinerary, payload)
    route_optimizer.enrich_itinerary(itinerary, payload, body.places or [])
    try:
        itinerary = validate_itinerary_plan(itinerary)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid structured itinerary: {type(exc).__name__}") from exc
    total = itinerary.get("budget_breakdown", {}).get("total", 0)
    record = {
        "id": itinerary.pop("id", None) or (trip_row["id"] if trip_row else database.new_id("it")),
        "request_id": request_id,
        "destination": itinerary.get("destination", payload.get("destination", "")),
        "starting_location": payload.get("starting_location", ""),
        "duration_days": payload.get("duration_days", 1),
        "travellers": payload.get("travellers", 1),
        "budget_inr": payload.get("budget_inr", 0),
        "estimated_total": total,
        "fits_budget": (itinerary.get("budget_verdict") or {}).get("fits_budget", total <= float(payload.get("budget_inr", 0) or 0)),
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


@app.post("/api/n8n/errors")
def log_workflow_error(payload: dict, x_internal_token: Optional[str] = Header(None)):
    require_internal_token(x_internal_token)
    database.log_event(payload.get("request_id"), "workflow_error", str(payload.get("error", "unknown"))[:2000])
    return {"status": "logged"}
