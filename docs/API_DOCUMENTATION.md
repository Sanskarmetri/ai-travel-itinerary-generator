# API Documentation

Base URL: `http://127.0.0.1:8000/api`
Interactive Swagger UI: `http://127.0.0.1:8000/docs`
Production-style Docker frontend: `http://localhost:8080/api`

All request/response bodies are JSON. Anonymous access works when no token is
supplied. A valid `Authorization: Bearer <token>` scopes trips to that account.
A supplied but invalid/expired token returns `401`. n8n callback endpoints require
`X-Internal-Token`. Account endpoints return `503` unless `AUTH_SECRET` is set.

---

## Public endpoints

### `GET /health`
Returns service status.
```json
{"status": "ok", "version": "2.0.0", "database": "sqlite", "mode": "..."}
```

### `GET /config`
Returns feature flags only — **never secrets**.
```json
{
  "services": {"n8n": false, "gemini": false, "weather": true, "places": false, "email": false},
  "active_mode": "mock",
  "gemini_model": null,
  "backend": {"name": "AI Travel Itinerary API", "version": "1.0.0", "database": "..."}
}
```

### `POST /auth/register`
Body: `{"name": "...", "email": "...", "password": "..."}`.
Returns `{"token": "...", "user": {...}}`. `503` when accounts are disabled,
`409` for a duplicate email.

### `POST /auth/login`
Body: `{"email": "...", "password": "..."}`. Returns a bearer token and public
profile. Wrong credentials return `401`.

### `GET /auth/me`
Requires `Authorization: Bearer <token>`; returns the public account profile.

### `POST /recommendations`
Body: `{"destination": "Coorg (Kodagu)", "interests": ["Nature"], "duration_days": 3, "budget_inr": 30000, "travellers": 2, "travel_type": "Friends", "limit": 6, "include_weather": false}`.
Returns ranked recommendations with `score`, component scores and reasons. The
engine is a content-based TF-IDF ranker, not collaborative filtering.

### `POST /itineraries/generate`
Generates and persists an itinerary.

Request body:
| Field | Type | Rules |
| --- | --- | --- |
| `starting_location` | string | 2–100 chars |
| `destination` | string | 2–100 chars; must be curated/supported |
| `travel_start_date` | date | `YYYY-MM-DD`, not in the past |
| `duration_days` | int | 1–15 |
| `travellers` | int | 1–20 |
| `budget_inr` | number | > 0 |
| `travel_type` | enum | Solo, Friends, Family, Couple |
| `transportation` | enum | Bike, Car, Bus, Train, Flight |
| `interests` | string[] | 1–5 from Nature, Adventure, Food, Historical Places, Shopping |
| `accommodation` | enum | Budget, Mid-range, Luxury |
| `additional_requirements` | string | optional, ≤ 800 chars |
| `email` | string | optional, valid email |
| `request_id` | string | optional internal correlation id |

Response `200`: complete trip object:
```json
{
  "id": "it_...", "request_id": "req_...", "created_at": "...",
  "destination": "Coorg (Kodagu)", "starting_location": "Bengaluru",
  "duration_days": 3, "travellers": 2, "budget_inr": 5000,
  "estimated_total": 4561, "fits_budget": true,
  "mode": "mock", "ai_source": "local_mock", "saved": false, "share_token": null,
  "request": {"...": "original payload"},
  "itinerary": {
    "destination": "Coorg (Kodagu)", "starting_location": "Bengaluru", "duration": 3,
    "overview": "...",
    "daily_itinerary": [{"day": 1, "title": "...", "activities": [
      {"time": "09:00", "place": "Abbey Falls", "description": "...", "estimated_cost": 100, "travel_duration": "30 min from Madikeri"}
    ]}],
    "budget_breakdown": {"transport": 625, "accommodation": 1178, "food": 1326, "activities": 1177, "miscellaneous": 344, "total": 4650},
    "travel_tips": [], "packing_suggestions": [], "alternative_activities": [],
    "food_recommendations": [], "accommodation_suggestions": [], "places_to_visit": [],
    "cost_disclaimer": "...", "original_estimated_total": 7970,
    "optimizations": [{"action": "...", "reason": "...", "savings": 722}],
    "budget_verdict": {
      "fits_budget": true, "original_total": 7970, "revised_total": 4650,
      "message": "...", "expensive_activities": [], "recommendations": []
    }
  },
  "weather": {"available": true, "source": "Open-Meteo API (live)", "location": "Madikeri", "temperature_2m": 22.5, "daily": []},
  "places": [],
  "data_quality": {"weather": "live", "places": "unavailable"},
  "warnings": ["No GOOGLE_PLACES_API_KEY set; place data was not retrieved."]
}
```

Errors: `422` with `{"detail": "Trip validation failed", "errors": [...]}` or Pydantic field errors.

### `GET /itineraries`
Returns the 100 most recent trips (newest first).

### `GET /itineraries/{trip_id}`
Returns one trip or `404`.

### `POST /itineraries/{trip_id}/save`
Toggles the saved flag. Response: `{"saved": true}`; `404` if missing.

### `POST /itineraries/{trip_id}/optimize-route`
Reorders coordinate-bearing stops with a nearest-neighbour heuristic and updates
the route estimate. Returns `{"trip": {...}, "route": {...}}`; `422` when fewer
than two mapped stops exist.

### `POST /itineraries/{trip_id}/replan`
Body: `{"additional_requirements": "...", "budget_inr": 30000, "duration_days": 4, "interests": ["Food"]}`.
All fields are optional. Creates and returns a **new** itinerary, preserving the
original, and records `itinerary.replanned_from`.

### `GET /itineraries/{trip_id}/pdf`
Streams a ReportLab PDF with itinerary, budget table and disclaimer (`application/pdf`).

### `POST /itineraries/{trip_id}/email`
Body: `{"email": "recipient@example.com"}`.
- `200`: `{"message": "Itinerary emailed to ..."}` with PDF attached.
- `503`: SMTP not configured (clear setup message).
- `502`: SMTP transport failure.

### `POST /itineraries/{trip_id}/share`
Creates/returns a random token: `{"share_token": "...", "url": "/shared/..."}`.

### `GET /shared/{token}`
Public read-only trip view; `404` for unknown tokens.

### `POST /itineraries/{trip_id}/assistant`
Body: `{"question": "What does it cost?"}`.
Response: `{"answer": "...", "source": "local_context" | "gemini", "history": [...]}`. Uses Gemini when configured; otherwise answers from the stored itinerary with estimates clearly labelled.

---

## n8n callback endpoints (internal)

Require header `X-Internal-Token: <INTERNAL_API_TOKEN>`. Missing/wrong token returns `401`.

### `POST /n8n/itineraries`
Body:
```json
{
  "request_id": "req_...",
  "itinerary": {"destination": "...", "daily_itinerary": [], "budget_breakdown": {...}},
  "weather": {}, "places": [], "mode": "n8n", "ai_source": "gemini",
  "warnings": [], "data_quality": {}
}
```
Response: `{"status": "saved", "id": "it_..."}`. The backend normalizes the itinerary and reuses the existing request record when available.

### `POST /n8n/errors`
Body: `{"request_id": "...", "error": "..."}`. Logs a `workflow_events` row and returns `{"status": "logged"}`.

---

## Validation and honesty conventions
- Structured itinerary fields are always present after normalization, even if an AI response is partial.
- `budget_verdict.fits_budget` is the authoritative answer on affordability, not `estimated_total` alone.
- `warnings[]` lists every degraded service; `data_quality` distinguishes `live` from `unavailable`.
- `mode` tells the UI which tier generated the plan: `n8n`, `gemini` or `mock`.
