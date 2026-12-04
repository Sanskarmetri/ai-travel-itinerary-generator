# System Architecture

## High-level view

```
Browser (React + Vite)
   │  POST /api/itineraries/generate
   ▼
FastAPI backend (validation → orchestrator)
   ├── SQLite (trip_requests, itineraries, assistant_messages, workflow_events)
   ├── Open-Meteo geocoding + forecast (live, no key)
   ├── Optional Google Places (key required)
   ├── [Tier 1] n8n webhook ──► Gemini API ──► callback /api/n8n/itineraries
   ├── [Tier 2] direct Gemini API when n8n unavailable
   └── [Tier 3] deterministic local mock engine when AI unavailable
   │
   ▼
Budget validator/optimizer → normalized JSON → response → dashboard, PDF, email, share
```

## Frontend architecture
- React 18 with React Router for pages: `/`, `/plan`, `/trip/:id`, `/trips`, `/saved`, `/about`, `/settings`, `/shared/:token`.
- Vite dev proxy and `VITE_API_BASE_URL` for API routing; no secrets live in the browser.
- Tailwind CSS utility components defined in `src/index.css` (`glass`, `card`, `btn`, `input`) create the Apple/Airbnb-inspired glassmorphism design.
- Recharts renders the budget pie chart; Lucide supplies icons.
- State is local React state; persistence is server-side SQLite. Theme preference is stored in `localStorage`.

## Backend modules
| Module | Responsibility |
| --- | --- |
| `config.py` | Lazy environment reads, `.env` loader, public (secret-free) configuration |
| `models.py` | Pydantic request models, enums, field and model validators |
| `validation.py` | Domain checks (supported destination, date window, numeric ranges) |
| `database.py` | Thread-safe SQLite helpers, JSON column decoding, share tokens |
| `weather.py` | Open-Meteo geocoding alias map + forecast, explicit failure notes |
| `places.py` | Optional Google Places API (New) text search |
| `gemini.py` | Gemini `generateContent` with `responseMimeType: application/json` |
| `mock_engine.py` | Curated destination data, activity templates, distance-based estimates |
| `optimizer.py` | Budget verdict, cheaper substitutions, recalculation and recommendations |
| `orchestrator.py` | Three-tier pipeline, normalization, warnings, persistence |
| `pdf.py` | ReportLab PDF document builder |
| `emailer.py` | SMTP SSL/STARTTLS delivery with PDF attachment |
| `main.py` | FastAPI routes, CORS, error handlers, assistant and n8n callbacks |

## Database schema (SQLite)
- `trip_requests(id, created_at, payload, source)`
- `itineraries(id, request_id, destination, ..., itinerary JSON, weather JSON, places JSON, data_quality JSON, warnings JSON, saved, share_token)`
- `assistant_messages(id, itinerary_id, role, message, created_at)`
- `workflow_events(id, request_id, event_type, detail, created_at)`

WAL mode and a write lock are used for concurrent local development.

## Data flow — request lifecycle
1. User submits the form; frontend validates required fields and posts JSON.
2. FastAPI validates with Pydantic (422 with field-level messages) then domain validation.
3. Weather is fetched for the destination (aliases: Coorg→Madikeri, Goa→Panjim); forecast dates are used when within Open-Meteo's horizon, otherwise a clearly-labelled current outlook.
4. Places are fetched only when `GOOGLE_PLACES_API_KEY` exists.
5. Orchestrator tries n8n, then Gemini, then mock. Every failure is appended to `warnings`.
6. Returned JSON is normalized into the documented itinerary schema.
7. Budget validator recomputes totals and applies reductions if needed; `fits_budget` is authoritative.
8. Record is persisted; response returns trip with mode, data-quality flags and warnings.
9. Frontend renders status banner, overview, chart, timeline and tools.

## Error handling strategy
| Failure | Behaviour |
| --- | --- |
| Missing/invalid field | 422 with friendly list; no external calls |
| Unsupported destination | 422 with supported-destination list |
| Weather API unreachable | `weather.available = false`, warning, no assumed conditions |
| Gemini HTTP error | Warning + next fallback tier |
| n8n webhook down | Warning + Gemini or mock fallback |
| SMTP unconfigured | 503 with setup instructions, no fake success |
| n8n callback without token | 401 |

## Security
- Keys read only server-side from environment; `/api/config` returns booleans, not values.
- Internal n8n→backend endpoints require `X-Internal-Token`.
- CORS is permissive for the academic demo; production should restrict origins.
- Shared links use random URL-safe tokens; no account data is exposed.

## Deployment view
Docker Compose defines `backend` (Python 3.12), `frontend` (Node 22) and `n8n` (official image) with named volumes for SQLite and n8n data. On a clean machine the ports are 8000, 5173 and 5678 respectively.
