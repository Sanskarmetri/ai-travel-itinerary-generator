# System Architecture

## High-level view

```mermaid
flowchart LR
    U[User] --> FE[React + Vite + Leaflet]
    FE -->|REST + optional bearer token| BE[FastAPI routers]
    BE <--> DB[(SQLite WAL)]
    BE -->|Tier 1| N8N[n8n compatibility / modular workflows]
    N8N --> GEO[Open-Meteo geocoding]
    GEO --> WX[Open-Meteo forecast]
    N8N --> PL[Google Places optional]
    N8N --> GM[Gemini optional]
    N8N -->|save + error callbacks| BE
    BE -->|Tier 2| GM
    BE -->|Tier 3| LOCAL[Labelled deterministic estimate]
    BE --> ML[TF-IDF recommendation engine]
    BE --> MAP[Nearest-neighbour route estimate]
    BE --> DOC[PDF / share / assistant]
    DOC --> FE
```

The backend chooses the first available generation tier and records the actual
source in `mode`/`ai_source`. Weather, Places, route values and recommendations
are separate evidence so the interface can distinguish live data from estimates.

## Frontend architecture

- React 18 + Vite 6 with React Router.
- Pages: `/`, `/plan`, `/trip/:id`, `/dashboard`, `/trips`, `/saved`, `/about`,
  `/settings`, `/login`, `/shared/:token`.
- One API client (`src/api/client.js`) sends JSON and an optional bearer token.
- Authentication state lives in `src/auth/AuthContext.jsx`; the token is stored in
  `localStorage` under `wanderly-token`.
- Tailwind utility classes plus shared primitives in `src/components/ui.jsx`
  provide the glassmorphism design system.
- Leaflet + OpenStreetMap render the map; Recharts renders budget charts; Lucide
  supplies icons. Map and budget panels are lazy-loaded.
- Theme preference is stored in `localStorage`; server data is never persisted in
  the browser except for the bearer token.

## Backend modules

| Module | Responsibility |
| --- | --- |
| `main.py` | FastAPI composition, lifespan, CORS, security headers, error envelopes |
| `deps.py` | Optional/required user dependencies, trip ownership, internal-token check |
| `routers/auth_routes.py` | Optional registration, login and profile |
| `routers/itineraries.py` | Generate, list, get, save, route, replan, PDF, email, share, assistant |
| `routers/recommendations.py` | Standalone explainable recommendations |
| `routers/n8n.py` | Protected n8n save and error callbacks |
| `config.py` | Lazy environment reads, `.env` loader, secret-free public configuration |
| `models.py` | Pydantic request models, enums, field/model validators |
| `validation.py` | Domain checks (destination, date window, numeric ranges) |
| `database.py` | SQLite persistence, WAL, additive migration, ownership filters |
| `auth.py` | PBKDF2-SHA256 passwords and HMAC bearer tokens |
| `weather.py` | Open-Meteo geocoding aliases + forecast with explicit failure notes |
| `places.py` | Optional Google Places API (New) with cache and rate limit |
| `gemini.py` | Gemini `generateContent` with timeout, retries and JSON parsing |
| `mock_engine.py` | Curated destination data and deterministic estimates |
| `ml/recommender.py` | TF-IDF/cosine ranking with component scores and reasons |
| `ml/evaluate.py` | Offline precision/recall/NDCG evaluation harness |
| `route_optimizer.py` | Coordinate enrichment, nearest-neighbour ordering, route estimate |
| `optimizer.py` | Budget verdict, substitutions, per-person/per-day insights |
| `orchestrator.py` | Three-tier generation pipeline, normalization, persistence |
| `schemas/` | Structured itinerary and recommendation contracts |
| `pdf.py` | ReportLab PDF document builder |
| `emailer.py` | SMTP SSL/STARTTLS delivery with PDF attachment |

## Database schema (SQLite)

- `trip_requests(id, created_at, payload, source)`
- `users(id, email UNIQUE NOCASE, name, password_hash, created_at)`
- `itineraries(id, request_id, user_id, created_at, destination, ..., itinerary JSON,
  weather JSON, places JSON, data_quality JSON, warnings JSON, saved, share_token)`
- `assistant_messages(id, itinerary_id, role, message, created_at)`
- `workflow_events(id, request_id, event_type, detail, created_at)`

WAL mode, `synchronous=NORMAL`, indexes and foreign keys are enabled. The `users`
table and `itineraries.user_id` column are added additively on startup so an older
database keeps its rows. SQLite remains a single-writer deployment; PostgreSQL is
documented future work for multiple backend replicas.

## Data flow — request lifecycle

1. The planner posts JSON. Optional account ownership is carried by a bearer token.
2. FastAPI/Pydantic validation returns 422 with field-level errors before any
   external call; domain validation checks destination, dates and ranges.
3. Weather is fetched from Open-Meteo. Forecast dates inside the API horizon use
   the forecast; otherwise the response carries a clearly labelled current outlook.
4. Google Places is called only when a key is configured.
5. The orchestrator tries n8n, then direct Gemini, then the deterministic local
   engine. Every failure is appended to `warnings`.
6. The itinerary is normalized to the structured schema, then recommendations,
   budget insights and route estimates are attached transparently.
7. The record is persisted with its owner (if any), mode and data-quality flags.
8. The frontend renders the status banner, overview, map, timeline, budget,
   recommendations, replan panel and companion assistant.

## Error handling strategy

| Failure | Behaviour |
| --- | --- |
| Missing/invalid field | 422 with a friendly list; no external calls |
| Unsupported destination | 422 with the supported-destination list |
| Weather unreachable | `weather.available = false`, warning, no assumed conditions |
| Gemini HTTP/parse error | Warning + next fallback tier |
| n8n webhook down | Warning + Gemini or local fallback |
| Places unavailable | Empty places + warning; no invented ratings |
| SMTP unconfigured | 503 with setup instructions, no fake success |
| n8n callback token missing/wrong | 401; callbacks fail closed |
| Invalid/expired account token | 401; never downgraded to anonymous |
| Foreign trip id | 404; does not confirm that the trip exists |
| Oversized request body | 413 before route handling |

## Security

- Secrets are read server-side only; `/api/config` returns booleans, never values.
- Internal n8n callbacks require `X-Internal-Token`; no insecure default exists.
- CORS is restricted to `CORS_ORIGINS`; the default allowlist contains local Vite
  origins only.
- Security headers are added by FastAPI and by the nginx production image.
- Accounts are optional and fail closed when `AUTH_SECRET` is missing or shorter
  than 16 characters. Anonymous planning remains available.
- Passwords use PBKDF2-HMAC-SHA256 with 260,000 iterations and a random salt.
- Tokens are HMAC-SHA256 signed with expiry; account-owned trips are visible only
  to their owner, and share links expose the plan without `user_id` or email.
- There is no general request rate limiting, email verification, password reset or
  refresh-token rotation yet; these are listed as future work.

## Deployment view

- Development: `docker-compose.yml` mounts source and runs the Vite dev server,
  FastAPI and n8n on ports 5173, 8000 and 5678.
- Production-style local stack: `docker-compose.prod.yml` builds a non-root backend
  image and an nginx frontend image, serves the SPA on port 8080 and proxies `/api`
  to the backend. The backend port is published on loopback only. n8n is behind the
  `automation` profile and is not publicly exposed.
- CI (`.github/workflows/ci.yml`) runs the 53-test backend suite, the frontend
  production build and Docker Compose configuration validation.
- SQLite and n8n data live in named volumes. Multi-node production requires
  PostgreSQL, shared rate-limit/session state and TLS termination.
