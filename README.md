# Wanderly 2.0 · AI Travel Companion

**AI Travel Companion 2.0** is a full-stack travel-planning platform built on the
original academic **AI Travel Itinerary Generator**. It keeps the React/Vite,
FastAPI, n8n, SQLite and Docker architecture while adding an explainable
recommendation engine, interactive maps, account-owned trips, a companion
dashboard, weather-aware planning, richer budgets, PDF/email delivery and
modular n8n workflows.

[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)](frontend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.12-009688?logo=fastapi&logoColor=white)](backend/)
[![n8n](https://img.shields.io/badge/n8n-workflows-EA4B71?logo=n8n&logoColor=white)](n8n/)
[![SQLite](https://img.shields.io/badge/SQLite-persistence-003B57?logo=sqlite&logoColor=white)](database/schema.sql)
[![Tests](https://img.shields.io/badge/tests-53%20passed-brightgreen)](tests/)
[![Report](https://img.shields.io/badge/report-25%20pages-blue)](submission/report/final_report.pdf)
[![Academic](https://img.shields.io/badge/ML%20Lab-24CIL57-purple)](submission/report/final_report.pdf)

> **Honest integration status.** The n8n compatibility workflow was previously
> executed end-to-end on this machine (execution #18). **Gemini, Google Places and
> SMTP are not configured in the submitted environment** because no valid
> credentials were supplied. Every unavailable path is labelled and falls back
> explicitly. The new modular n8n exports are structurally validated by tests but
> have **not** been claimed as live-executed. Open-Meteo weather and
> OpenStreetMap tiles are keyless public services.

---

## Table of contents

1. [What is new in 2.0](#1-what-is-new-in-20)
2. [Screenshots and evidence](#2-screenshots-and-evidence)
3. [Features](#3-features)
4. [Architecture](#4-architecture)
5. [Recommendation engine](#5-recommendation-engine)
6. [Maps and route estimates](#6-maps-and-route-estimates)
7. [n8n workflows](#7-n8n-workflows)
8. [API](#8-api)
9. [Authentication and privacy](#9-authentication-and-privacy)
10. [Installation](#10-installation)
11. [Environment variables](#11-environment-variables)
12. [Running the app](#12-running-the-app)
13. [Tests and verification](#13-tests-and-verification)
14. [Project structure](#14-project-structure)
15. [Limitations](#15-limitations)
16. [Future work](#16-future-work)
17. [Academic information](#17-academic-information)
18. [Submission package](#18-submission-package)

---

## 1. What is new in 2.0

| Area | Added in 2.0 |
| --- | --- |
| Experience | New landing page, companion dashboard, advanced planner presets, live trip summary, account menu, light/dark theme |
| Recommendations | Genuine content-based TF-IDF/cosine ranker with component scores, explanations, offline evaluation and API |
| Maps | Leaflet + OpenStreetMap tabs, markers, route polyline, distance/time estimates and reordering action |
| Planning | Weather context, per-person/per-day budget insight, category percentages, data-quality signals |
| Accounts | Optional registration/login, PBKDF2 password hashing, HMAC bearer tokens, per-account trip isolation |
| Replanning | New backend endpoint and UI that generates a revised itinerary while preserving the original |
| Documents | Richer PDF with budget metrics, route summary, weather, recommendations and truthfulness notes |
| Backend | Router-based API composition, shared dependencies, WAL mode, additive migration, richer n8n callbacks |
| n8n | Nine modular workflow exports covering intake, research, generation, recommendations, budget, verification, delivery, replanning and errors |
| Delivery | CI workflow, production-style Dockerfiles and nginx bundle, deployment/security documentation |

The original 30-node compatibility workflow and the existing final report remain
in place.

## 2. Screenshots and evidence

All screenshots below were captured from the running local services on
**30 November 2026**. Full-size files are in
[`submission/evidence/screenshots/`](submission/evidence/screenshots/).

| n8n workflow canvas | n8n execution history |
| --- | --- |
| ![n8n workflow canvas](submission/evidence/screenshots/fresh_03_n8n_workflow_editor.png) | ![n8n executions](submission/evidence/screenshots/fresh_06_n8n_executions.png) |
| **Execution #18 — Coorg** | **Backend configuration** |
| ![n8n execution 18](submission/evidence/screenshots/fresh_07_n8n_execution_18.png) | ![backend config](submission/evidence/screenshots/fresh_11_backend_config.png) |

| Trip planner (original UI) | Generated Coorg itinerary (original UI) |
| --- | --- |
| ![React trip planner](submission/evidence/screenshots/fresh_09_frontend_planner.png) | ![Generated Coorg itinerary](submission/evidence/screenshots/fresh_10_coorg_itinerary.png) |

Additional captures: [n8n overview](submission/evidence/screenshots/fresh_01_n8n_overview.png) ·
[workflow list](submission/evidence/screenshots/fresh_02_n8n_workflow_list.png) ·
[credentials area](submission/evidence/screenshots/fresh_04_n8n_credentials.png) ·
[variables](submission/evidence/screenshots/fresh_05_n8n_variables.png) ·
[execution #19](submission/evidence/screenshots/fresh_08_n8n_execution_19.png).

Demonstration video:
[`submission/video/AI_Travel_Itinerary_Demo.mp4`](submission/video/AI_Travel_Itinerary_Demo.mp4)
(2:29 walkthrough of the original app, API and n8n execution history).

## 3. Features

### Premium frontend

- Landing page with product story, feature sections and clear CTAs.
- Advanced planner with destination presets, interests, transport, travel style,
  accommodation, email and optional account ownership.
- Live summary of nights, travellers, budget and per-person-per-day cost.
- Companion dashboard with real trip-derived statistics, upcoming trip, saved
  count, destination footprint, readiness and budget health.
- Itinerary dashboard with overview, interactive map, day-wise timeline, budget,
  tips and follow-up assistant.
- Explainable recommendation cards with score components and reasons.
- Replan panel with quick revision suggestions and a new-budget field.
- PDF export, share links, saved trips and email delivery when configured.
- Responsive glassmorphism UI, Lucide icons, Recharts, Tailwind and dark mode.

### FastAPI backend

- Pydantic v2 + domain validation with structured error envelopes.
- Router-based composition: auth, itineraries, recommendations and n8n callbacks.
- Three-tier generation: **n8n → direct Gemini → deterministic local estimate**.
- Weather-aware planning with keyless Open-Meteo geocoding and forecast.
- Optional Google Places enrichment with caching, rate limiting and field masks.
- Server-side Gemini client with timeout, retries, backoff and structured parsing.
- Transparent budget optimiser and per-person/per-day insights.
- Route optimisation using a deterministic nearest-neighbour heuristic.
- PDF export with ReportLab and optional SMTP delivery.
- SQLite persistence with WAL mode, indexes and additive account migration.
- Security headers, restricted CORS and fail-closed internal callbacks.

### n8n

- Original 30-node compatibility workflow retained.
- Nine modular exports for request, research, generation, recommendations,
  budget, verification, delivery, replanning and error management.
- Gemini keys sent in the `x-goog-api-key` header, never in a query string.
- Protected save/error callbacks using `X-Internal-Token`.
- No credentials embedded in the exported JSON.

## 4. Architecture

```mermaid
flowchart LR
    U[User] --> FE[React + Vite + Leaflet]
    FE -->|REST + optional bearer token| BE[FastAPI routers]
    BE <--> DB[(SQLite WAL)]
    BE -->|Tier 1| N8N[n8n compatibility / modular workflows]
    N8N --> GEO[Open-Meteo geocoding]
    GEO --> WX[Open-Meteo weather]
    N8N --> PL[Google Places optional]
    N8N --> GM[Gemini optional]
    N8N -->|save + error callbacks| BE
    BE -->|Tier 2| GM
    BE -->|Tier 3| LOCAL[Labelled deterministic estimate]
    BE --> ML[TF-IDF recommendation engine]
    BE --> MAP[Route heuristic]
    BE --> DOC[PDF / share / assistant]
    DOC --> FE
```

Generation chooses the first available tier and records the actual source. Weather,
Places, route estimates and recommendations are attached as separate evidence so
the UI can distinguish live data from estimates.

## 5. Recommendation engine

The recommender lives in
[`backend/app/ml/recommender.py`](backend/app/ml/recommender.py) and is genuinely
independent of itinerary generation. It ranks 42 curated attractions across six
supported destinations using TF-IDF features and cosine similarity, then combines
transparent component scores:

- interest and text similarity;
- destination/category match;
- weather suitability;
- budget fit;
- family/traveller suitability;
- diversity penalty across duplicate categories;
- explicit editorial quality prior.

Each result includes a calculated score, component breakdown and human-readable
reasons. It does **not** claim to be a trained collaborative-filtering model.

Offline evaluation on 46 synthetic scenarios is documented in
[`docs/ML_RECOMMENDATION_ENGINE.md`](docs/ML_RECOMMENDATION_ENGINE.md):

| Metric | Result |
| --- | --- |
| Precision@5 | 0.5565 |
| Recall@5 | 0.9757 |
| NDCG@5 | 1.0000 |
| Coverage | 1.0000 |

These numbers come from a small synthetic set with editorial labels, not real-user
behaviour. They demonstrate correctness and explainability, not production
recommendation accuracy.

## 6. Maps and route estimates

- Leaflet + OpenStreetMap with attribution, markers and a route polyline.
- Coordinates come from generated activities or verified Places results.
- Missing coordinates produce a clear fallback; they are never made up.
- The route reorder action applies nearest-neighbour ordering.
- Distance is straight-line Haversine × 1.25 to approximate road distance.
- Time is a heuristic based on estimated distance and a modest speed assumption.

There is **no live traffic, turn-by-turn routing or booking availability**. The UI
and PDF label these values as estimates.

## 7. n8n workflows

The compatibility export is
[`n8n/travel_itinerary_workflow.json`](n8n/travel_itinerary_workflow.json)
(30 nodes, webhook path `travel-itinerary`). It was imported into local Docker n8n,
activated and exercised through the real webhook; execution #18 produced a
three-day Coorg plan with live weather and a labelled local estimate because no
Gemini key was configured.

The modular exports are in
[`n8n/workflows/`](n8n/workflows/README.md):

| Module | Responsibility |
| --- | --- |
| `01_request_intake.json` | Validate and normalise the trip request |
| `02_research_weather_places.json` | Geocode, fetch weather, optional Places |
| `03_itinerary_generation.json` | Build prompt and call Gemini |
| `04_recommendations.json` | Call the standalone recommendation API |
| `05_budget_validation.json` | Category totals, fit verdict and insights |
| `06_quality_verification.json` | Required fields, activities, coordinates, source coverage |
| `07_delivery.json` | Protected save callback and optional email |
| `08_replanning.json` | Load a trip, merge changes, generate a revised plan |
| `09_error_management.json` | Sanitise and persist workflow errors |

The exports are generated from
[`n8n/build_modular_workflows.py`](n8n/build_modular_workflows.py) and validated
by `tests/test_n8n_workflows.py` for JSON shape, unique node names, valid
connections, stage coverage and accidental secret patterns.

## 8. API

### Public / user endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service, version and database mode |
| `GET` | `/api/config` | Integration booleans and model name; never secrets |
| `POST` | `/api/auth/register` | Create an account when `AUTH_SECRET` is set |
| `POST` | `/api/auth/login` | Obtain a bearer token |
| `GET` | `/api/auth/me` | Current account profile |
| `POST` | `/api/recommendations` | Explainable attraction recommendations |
| `POST` | `/api/itineraries/generate` | Validate and generate a trip |
| `GET` | `/api/itineraries` | List the caller's accessible trips |
| `GET` | `/api/itineraries/{id}` | Fetch one owned/shared trip |
| `POST` | `/api/itineraries/{id}/save` | Toggle saved state |
| `POST` | `/api/itineraries/{id}/optimize-route` | Reorder stops and re-estimate the route |
| `POST` | `/api/itineraries/{id}/replan` | Create a revised itinerary |
| `GET` | `/api/itineraries/{id}/pdf` | Download the PDF |
| `POST` | `/api/itineraries/{id}/email` | Email the PDF when SMTP is configured |
| `POST` | `/api/itineraries/{id}/assistant` | Ask a follow-up question |
| `POST` | `/api/itineraries/{id}/share` | Create a read-only share token |
| `GET` | `/api/shared/{token}` | Read a shared itinerary |

### Internal callbacks

| Method | Path | Protection |
| --- | --- | --- |
| `POST` | `/api/n8n/itineraries` | `X-Internal-Token` must match `INTERNAL_API_TOKEN` |
| `POST` | `/api/n8n/errors` | `X-Internal-Token` must match `INTERNAL_API_TOKEN` |

Swagger UI is available at `http://127.0.0.1:8000/docs`. The API contract is
described in [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md).

### Integration status

| Integration | Required variables | Current status |
| --- | --- | --- |
| n8n compatibility workflow | `N8N_WEBHOOK_URL`, `INTERNAL_API_TOKEN`, `BACKEND_URL` | Configured; execution #18 recorded |
| Modular n8n exports | Same env plus optional AI keys | Static validation only |
| Open-Meteo | none | Live, keyless |
| Gemini | `GEMINI_API_KEY`, optional `GEMINI_MODEL` | Not configured; labelled fallback |
| Google Places | `GOOGLE_PLACES_API_KEY` | Not configured; empty result and warning |
| SMTP | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | Not configured; HTTP 503 |
| Accounts | `AUTH_SECRET` | Disabled unless configured; anonymous mode still works |
| Google Maps | none | Not used; Leaflet/OpenStreetMap instead |

## 9. Authentication and privacy

- Accounts are optional and backwards compatible. Anonymous planning still works.
- Passwords use PBKDF2-HMAC-SHA256 with 260,000 iterations and a random 16-byte salt.
- Tokens are HMAC-SHA256 signed payloads with expiry; they are never stored server-side.
- Account-owned trips are visible only to their owner. Anonymous callers see only
  anonymous trips. Other-account access returns 404 rather than confirming an id.
- A supplied invalid/expired token returns 401; it is never downgraded to anonymous.
- Share links are public only after the owner explicitly creates a token.
- Empty `AUTH_SECRET` disables registration/login rather than enabling a weak default.

Full details: [`docs/DEPLOYMENT_AND_SECURITY.md`](docs/DEPLOYMENT_AND_SECURITY.md).

## 10. Installation

### Prerequisites

- Python **3.12**
- Node.js **18+** (Node 22 recommended)
- Git
- Docker Desktop for n8n or the full stack

```bash
git clone https://github.com/Sanskarmetri/ai-travel-itinerary-generator.git
cd ai-travel-itinerary-generator

python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt

cd frontend
npm install
cd ..
```

## 11. Environment variables

```bash
cp .env.example backend/.env
```

Minimum n8n path:

```dotenv
N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/travel-itinerary
N8N_TIMEOUT_SECONDS=45
INTERNAL_API_TOKEN=replace-with-a-long-random-value
BACKEND_URL=http://127.0.0.1:8000
DATABASE_PATH=backend/data/travel.db
```

Optional integrations:

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash
GOOGLE_PLACES_API_KEY=

AUTH_SECRET=
AUTH_TOKEN_TTL_HOURS=168

SMTP_HOST=
SMTP_PORT=465
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=
```

Generate shared secrets with `openssl rand -hex 32`. Never commit `.env` files.

Frontend:

```bash
cat > frontend/.env.local <<'EOF'
VITE_API_BASE_URL=http://127.0.0.1:8000
EOF
```

## 12. Running the app

### Development

```bash
# Terminal 1
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000

# Terminal 2
cd frontend && npm run dev
```

Open <http://localhost:5173>. Swagger: <http://127.0.0.1:8000/docs>.

### n8n (optional)

```bash
docker compose up -d n8n
```

Open <http://localhost:5678>, import
[`n8n/travel_itinerary_workflow.json`](n8n/travel_itinerary_workflow.json),
confirm webhook path `travel-itinerary`, set the shared token and activate it.
Then set `N8N_WEBHOOK_URL` in `backend/.env` and restart the backend. n8n is bound
to loopback only.

### Production-style local stack

```bash
docker compose -f docker-compose.prod.yml up --build
```

Open <http://localhost:8080>. This builds a non-root backend image and an nginx
frontend image that proxies `/api` to the backend. n8n is behind the `automation`
profile and is not published publicly. See
[`docs/DEPLOYMENT_AND_SECURITY.md`](docs/DEPLOYMENT_AND_SECURITY.md).

## 13. Tests and verification

```bash
backend/.venv/bin/python -m pytest tests -q   # 53 passed
cd frontend && npm run build                  # production build passes
```

The suite covers validation, generation fallbacks, budget truthfulness, PDF,
sharing, authentication and trip isolation, route optimisation, replanning,
recommendations, n8n callback security, request-size limits and modular workflow
structure. The frontend build currently emits `index` ≈ 292 kB, `BudgetPanel` ≈
390 kB and `MapPanel` ≈ 162 kB after lazy loading.

A separate local HTTP smoke test against a real Uvicorn server verified health,
recommendations, anonymous generation, registration, account-owned generation,
route optimisation, replanning and share-link redaction on an isolated temporary
database. It used live Open-Meteo weather and the labelled local generation mode;
it did not claim Gemini or Places success.

Offline recommendation evaluation and known limits:
[`docs/ML_RECOMMENDATION_ENGINE.md`](docs/ML_RECOMMENDATION_ENGINE.md).

## 14. Project structure

```text
ai-travel-itinerary-generator/
├── backend/
│   ├── app/
│   │   ├── main.py                App composition, middleware, error envelopes
│   │   ├── deps.py                Auth, ownership and internal-token dependencies
│   │   ├── routers/               Auth, itineraries, recommendations, n8n callbacks
│   │   ├── orchestrator.py        n8n → Gemini → local fallback pipeline
│   │   ├── ml/recommender.py      TF-IDF recommendation engine
│   │   ├── route_optimizer.py     Nearest-neighbour route heuristic
│   │   ├── weather.py             Open-Meteo geocoding and forecast
│   │   ├── places.py              Google Places with cache/rate limit
│   │   ├── optimizer.py           Budget optimisation and insights
│   │   ├── pdf.py / emailer.py    PDF and optional SMTP delivery
│   │   └── database.py            SQLite persistence and migration
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/pages/                 Home, Plan, Result, Dashboard, Login, Trips, Saved, Settings, Shared
│   ├── src/components/            Map, budget, recommendations, replan, assistant, layout
│   ├── src/auth/AuthContext.jsx   Browser session state
│   ├── nginx.conf
│   └── Dockerfile
├── n8n/
│   ├── travel_itinerary_workflow.json
│   ├── build_modular_workflows.py
│   └── workflows/                 Nine modular exports
├── database/schema.sql
├── docs/
├── tests/
├── screenshots/
└── submission/                    Report, evidence, video and workflow export
```

The final report, screenshots, video and workflow evidence remain inside
`submission/` exactly as submitted.

## 15. Limitations

- Gemini, Google Places and SMTP are not configured; their success paths are not
  claimed as live-verified in this environment.
- The modular n8n exports pass static tests but have not been executed live with
  real credentials.
- Recommendation metrics come from a small synthetic evaluation with editorial
  labels. This is not collaborative filtering and not production accuracy.
- Route distances are Haversine × 1.25 heuristics; there is no traffic, turn-by-turn
  routing or live geocoding of every generated place.
- Costs, opening hours and availability are estimates, not booking quotes.
- Destination coverage is curated: Coorg, Mysuru, Goa, Jaipur, Munnar and Hampi.
- SQLite is single-node. Multi-replica deployment requires PostgreSQL and shared
  rate-limit/session infrastructure.
- No email verification, password reset, refresh-token rotation, OAuth or
  account-deletion UI yet.
- No Playwright end-to-end or visual-regression suite yet.
- n8n binds to loopback and is not hardened for public exposure.
- OpenStreetMap tiles require internet access and attribution must remain visible.

## 16. Future work

1. Verify Gemini, Places and SMTP success paths with real credentials.
2. Migrate persistence to PostgreSQL with Alembic migrations.
3. Add email verification, password reset and refresh-token rotation.
4. Integrate live transport/hotel pricing and real routing APIs.
5. Add Playwright end-to-end and accessibility testing.
6. Add structured logs, metrics, traces and workflow alerting.
7. Add notification preferences and saved traveller profiles.
8. Expand the curated destination and attraction dataset.
9. Add server-side rate limiting for auth and generation endpoints.
10. Deploy n8n behind authenticated HTTPS with managed secret storage.

## 17. Academic information

| Field | Details |
| --- | --- |
| Institution | M. S. Ramaiah Institute of Technology, Bengaluru |
| Department | Computer Science and Engineering (AI & ML) |
| Subject | **Machine Learning Laboratory** |
| Subject code | **24CIL57** |
| Faculty / Guide | **Hemavathi** |
| Academic year | 2025–2026 |
| Project title | AI-Based Travel Itinerary Generator using n8n and Generative AI |

### Students

| Name | USN |
| --- | --- |
| **Sanskar Metri** | **1MS24CI106** |
| **Vikas** | **1MS24CI139** |
| **Srikar Vellanki** | **1MS24CI127** |

The final 25-page report retains this information, the RIT template and the
genuine evidence screenshots.

## 18. Submission package

| Deliverable | Location |
| --- | --- |
| Final report (25 pages) | [`submission/report/final_report.pdf`](submission/report/final_report.pdf) |
| Versioned copy | [`submission/report/final_report_v5.pdf`](submission/report/final_report_v5.pdf) |
| Report audit | [`submission/report/REPORT_AUDIT.md`](submission/report/REPORT_AUDIT.md) |
| Evidence and transcripts | [`submission/evidence/`](submission/evidence/) |
| Demonstration video | [`submission/video/AI_Travel_Itinerary_Demo.mp4`](submission/video/AI_Travel_Itinerary_Demo.mp4) |
| Compatibility workflow export | [`submission/workflow/travel_itinerary_workflow.json`](submission/workflow/travel_itinerary_workflow.json) |
| Deployment and security | [`docs/DEPLOYMENT_AND_SECURITY.md`](docs/DEPLOYMENT_AND_SECURITY.md) |
| ML evaluation | [`docs/ML_RECOMMENDATION_ENGINE.md`](docs/ML_RECOMMENDATION_ENGINE.md) |
| Technical audit | [`docs/PHASE1_TECHNICAL_AUDIT.md`](docs/PHASE1_TECHNICAL_AUDIT.md) |

---

Built as an academic Machine Learning Laboratory project. The implementation
prefers transparent fallbacks, structured output, reproducible tests and labelled
evidence over exaggerated claims.
