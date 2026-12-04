# AI Travel Itinerary Generator using n8n and Generative AI

A full-stack academic project that turns a short trip brief into a practical, budget-aware, day-wise travel plan. The system combines a **React** dashboard, a validated **FastAPI** backend, **SQLite** persistence and a published **n8n** workflow that coordinates weather, optional Google Places enrichment and optional Gemini generation.

[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)](frontend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python%203.12-009688?logo=fastapi&logoColor=white)](backend/)
[![n8n](https://img.shields.io/badge/n8n-workflow-EA4B71?logo=n8n&logoColor=white)](n8n/)
[![SQLite](https://img.shields.io/badge/SQLite-persistence-003B57?logo=sqlite&logoColor=white)](database/schema.sql)
[![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)](frontend/)
[![Tests](https://img.shields.io/badge/tests-23%20passed-brightgreen)](docs/TESTING_REPORT.md)
[![Report](https://img.shields.io/badge/report-25%20pages-blue)](submission/report/final_report.pdf)
[![Academic](https://img.shields.io/badge/ML%20Lab-24CIL57-purple)](submission/report/final_report.pdf)

> **Honest integration status:** the n8n workflow is configured and was verified end-to-end on this machine. **Gemini, Google Places and SMTP/email are not configured** because no valid credentials were supplied; the application labels those paths explicitly as unavailable or as a local estimate. Live weather comes from the keyless Open-Meteo API. Do not read this README as a claim that paid AI or email features work without keys.

---

## Table of contents

1. [Introduction](#1-introduction)
2. [Problem statement](#2-problem-statement)
3. [Objectives](#3-objectives)
4. [Features](#4-features)
5. [Technology stack](#5-technology-stack)
6. [System architecture](#6-system-architecture)
7. [n8n workflow explanation](#7-n8n-workflow-explanation)
8. [Frontend and backend integration](#8-frontend-and-backend-integration)
9. [API configuration](#9-api-configuration)
10. [Installation on macOS](#10-installation-on-macos)
11. [Environment variable setup](#11-environment-variable-setup)
12. [How to run the application](#12-how-to-run-the-application)
13. [Screenshots and demonstration](#13-screenshots-and-demonstration)
14. [Project structure](#14-project-structure)
15. [Known limitations](#15-known-limitations)
16. [Future enhancements](#16-future-enhancements)
17. [Academic project information](#17-academic-project-information)
18. [Submission package](#18-submission-package)

---

## 1. Introduction

Travel planning usually means stitching together transport, stay, food, attractions, weather and cost from several unrelated sources. Generic AI chat answers can be fluent but may invent prices, opening hours or availability. This project explores a more controlled approach: **n8n acts as the central integration and control layer**, and every stage returns structured data that the backend can validate and store.

A user fills in a planner form (origin, destination, dates, duration, travellers, budget, travel style, transport, interests and accommodation). The React frontend sends the request to FastAPI. FastAPI validates it, calls the published n8n webhook, and normalises the response. The n8n workflow validates again, geocodes the destination, fetches live weather, checks optional Places and Gemini configuration, builds a structured itinerary, validates the budget and saves the result through an internal callback. If n8n is unavailable, the backend can use direct Gemini or a clearly labelled deterministic estimate, so the UI still works and every fallback is disclosed.

## 2. Problem statement

Manual itinerary planning is time-consuming and fragmented. Users must compare routes, weather, attractions, food, accommodation and cost across multiple websites, then fit them into one budget. Unstructured AI output adds a second problem: it can sound authoritative while containing unverified prices or hours.

The project addresses both issues by:

- collecting a complete trip brief in one form;
- orchestrating external data and AI steps in a visible n8n workflow;
- requiring structured JSON rather than free-form prose;
- validating and optimising the budget instead of pretending every plan fits;
- reporting the difference between live data, AI output and local estimates;
- persisting every result so it can be reviewed, shared or exported as a PDF.

## 3. Objectives

1. Build a usable React frontend for planning, viewing, saving and sharing trips.
2. Validate all trip inputs in FastAPI with clear HTTP 400/422 errors.
3. Publish an importable n8n workflow that coordinates validation, weather, optional Places, optional Gemini, budget checks, persistence and response.
4. Integrate Google Gemini through a strict structured-JSON prompt when a key is configured.
5. Integrate Google Places for optional place enrichment when a key is configured.
6. Preserve SQLite as the project database and store requests, itineraries, assistant messages and workflow events.
7. Make the system honest: no fabricated AI output, no false “fits budget” claim and no fake integration success.
8. Provide PDF export, share links, a follow-up assistant and a documented test suite.
9. Package the source, report, evidence, screenshots and demonstration video for academic submission.

## 4. Features

### Frontend

- Landing page and a 12-field trip planner.
- Interest and transport selection cards, date picker and budget input.
- Generated itinerary dashboard with overview, day-wise timeline, budget chart, map links, food/stay suggestions, weather, tips, packing list and alternatives.
- Previous trips, saved itineraries, settings/integration status and a read-only shared itinerary view.
- Follow-up assistant panel for budget, food, stay, weather, packing and timing questions.
- Responsive glassmorphism UI with light/dark theme, Lucide icons and Recharts.
- PDF export and share-link controls.

### Backend

- FastAPI REST API with Pydantic validation and domain checks.
- SQLite persistence for requests, itineraries, messages and workflow events.
- Three-tier generation: **n8n webhook → direct Gemini → deterministic local estimate**.
- Budget optimiser that detects overspend, suggests cheaper alternatives and never falsely claims a plan fits.
- Live Open-Meteo geocoding and weather (no API key).
- Optional Google Places lookup.
- PDF generation with ReportLab.
- Optional SMTP delivery with a truthful HTTP 503 when unconfigured.
- Internal n8n callbacks protected by a shared `X-Internal-Token` header.

### n8n workflow

- 30 nodes, webhook path `travel-itinerary`, published workflow ID `MEbay6fZGP8J3FDb`.
- Input validation with HTTP 400 and HTTP 422 response branches.
- Destination/date checks, geocoding, live weather, optional Places, optional Gemini.
- Structured itinerary parsing, budget validation, formatting, save callback and frontend response.
- Post-response optional email branch.
- Error Trigger branch that logs failures to the backend.
- No credentials or key values embedded in the exported JSON.

### Quality and evidence

- 23 automated tests passing (`pytest`).
- Production frontend build verified with Vite.
- Genuine n8n, frontend and API screenshots.
- 25-page final academic report and a 2:29 demonstration video.

## 5. Technology stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| Frontend | React 18, Vite 6, React Router, Tailwind CSS, Recharts, Lucide | Planner, dashboard, charts, navigation |
| Backend | Python 3.12, FastAPI, Pydantic v2, Uvicorn, HTTPX | Validation, orchestration, API |
| Workflow | n8n (Docker) | Visual automation, validation branches, external API calls |
| AI | Google Gemini API (optional) | Structured itinerary generation when `GEMINI_API_KEY` is set |
| Places | Google Places API (optional) | Place enrichment when `GOOGLE_PLACES_API_KEY` is set |
| Weather | Open-Meteo | Live geocoding and forecast, no key |
| Database | SQLite (WAL mode) | Requests, itineraries, messages, events |
| Documents | ReportLab | Server-side PDF export |
| Email | SMTP (optional) | Itinerary delivery when configured |
| Containers | Docker Compose | Backend, frontend and n8n services |
| Tests | Pytest + FastAPI TestClient | Validation, fallbacks, optimiser, workflow JSON |

## 6. System architecture

```mermaid
flowchart LR
    U[User] --> FE[React + Vite frontend]
    FE -->|POST /api/itineraries/generate| BE[FastAPI backend]
    BE <--> DB[(SQLite)]
    BE -->|Tier 1: webhook| N8N[n8n workflow<br/>travel-itinerary]
    N8N --> GEO[Open-Meteo geocoding]
    GEO --> WX[Open-Meteo weather]
    N8N --> PL[Google Places<br/>optional]
    N8N --> GM[Google Gemini<br/>optional]
    N8N -->|save callback| BE
    N8N -->|structured response| BE
    BE -->|Tier 2: direct call| GM
    BE -->|Tier 3: fallback| MOCK[Deterministic local estimate]
    BE --> DOC[PDF / share / assistant]
    DOC --> FE
```

The backend chooses the first available tier:

1. **n8n webhook** — the preferred path; the workflow performs the external coordination.
2. **Direct Gemini** — used when no n8n webhook is configured or the webhook fails, and a Gemini key is present.
3. **Local estimate** — deterministic, clearly labelled as an estimate when no AI service is available.

Weather is fetched separately by the backend for the response and is also fetched inside the n8n workflow. Every failure is appended to `warnings`; the frontend displays a truthfulness banner based on `mode`, `ai_source` and `data_quality`.

## 7. n8n workflow explanation

The importable workflow is [`n8n/travel_itinerary_workflow.json`](n8n/travel_itinerary_workflow.json) (30 nodes). The submission package also includes the published export at [`submission/workflow/travel_itinerary_workflow.json`](submission/workflow/travel_itinerary_workflow.json).

### Main path

```text
Webhook Trigger
  → Validate User Input
    → Input Valid? ──false──► Respond Validation Error (HTTP 400)
    → Extract Trip Information
      → Check Destination and Dates
        → Destination and Dates OK? ──false──► Respond Invalid Destination (HTTP 422)
        → Prepare Weather Query
          → Geocode Destination (Open-Meteo)
            → Fetch Weather Information (Open-Meteo)
              → Check Places API Configured
                → Places Configured? ──true──► Fetch Places Information (Google Places)
                                     └─false──► Places Not Configured
                  → Prepare AI Context
                    → Load Gemini System Prompt
                      → Gemini AI Agent (HTTP; uses Gemini only when a key exists)
                        → Generate Structured Itinerary
                          → Budget Validation
                            → Format Travel Plan
                              → Save Itinerary (FastAPI callback)
                                → Respond to Frontend (HTTP 200)
                                  → Email Requested? → Email Enabled? → Send Email / Email Skipped
Error Trigger → Prepare Error Log → Log Workflow Error (FastAPI callback)
```

### What each stage does

| Stage | Responsibility |
| --- | --- |
| Webhook + validation | Accepts the trip JSON, normalises fields, rejects missing data with HTTP 400 |
| Destination/date check | Rejects unsupported destinations and invalid dates with HTTP 422 |
| Geocoding + weather | Uses Open-Meteo; weather failure is recorded, not invented |
| Places check | Calls Google Places only when `GOOGLE_PLACES_API_KEY` exists; otherwise returns `not_configured` |
| Gemini | Sends a strict JSON prompt; without a key it returns a labelled local estimate |
| Structured parsing | Strips code fences, parses JSON and validates the itinerary shape |
| Budget validation | Recomputes totals and produces an honest `fits_budget` verdict |
| Save callback | Posts the result to `POST /api/n8n/itineraries` with `X-Internal-Token` |
| Response | Returns the structured result to the backend/frontend |
| Email/error branches | Optional email and an error log callback; no credentials are embedded |

### Verified execution

The workflow was imported into a local Docker n8n instance, activated and exercised through the real webhook. A Coorg request (3 days, 2 travellers, ₹5,000) produced execution **#18** with a three-day plan, an estimated total of **₹4,964**, live weather and `ai_source: local_estimate` because no Gemini key was configured. The execution list and detail are included in the screenshot gallery and the report.

## 8. Frontend and backend integration

- The browser talks only to FastAPI; API keys never enter the frontend bundle.
- The API client is [`frontend/src/api/client.js`](frontend/src/api/client.js). It reads `VITE_API_BASE_URL` and calls `/api/...` endpoints.
- The backend enables CORS for local development and exposes `/api/config` with **booleans only** — never key values.
- Generation flow:
  1. `Plan.jsx` collects and validates the form.
  2. `POST /api/itineraries/generate` sends the trip JSON.
  3. FastAPI validates with Pydantic and `validation.py`.
  4. `orchestrator.py` calls n8n, direct Gemini or the local engine.
  5. The response is normalised and persisted in SQLite.
  6. `Result.jsx` renders the dashboard, status banner, timeline, budget chart and assistant.
- The frontend uses standard ports `5173` (dev) and `8000` (API). The screenshots were captured on `5180`/`8010` because those ports were occupied on the recording machine; the code is port-agnostic. Set `VITE_API_BASE_URL` to match whichever backend port you use.

## 9. API configuration

### Public endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service and database health |
| `GET` | `/api/config` | Integration booleans, active mode and model name (no secrets) |
| `POST` | `/api/itineraries/generate` | Validate and generate an itinerary |
| `GET` | `/api/itineraries` | List stored trips |
| `GET` | `/api/itineraries/{id}` | Fetch one trip |
| `POST` | `/api/itineraries/{id}/save` | Toggle saved state |
| `GET` | `/api/itineraries/{id}/pdf` | Download a generated PDF |
| `POST` | `/api/itineraries/{id}/email` | Send the itinerary when SMTP is configured |
| `POST` | `/api/itineraries/{id}/share` | Create a read-only share token |
| `GET` | `/api/shared/{token}` | Read a shared itinerary |
| `POST` | `/api/itineraries/{id}/assistant` | Ask a follow-up question |

### Internal n8n callbacks

| Method | Path | Protection |
| --- | --- | --- |
| `POST` | `/api/n8n/itineraries` | `X-Internal-Token` must match `INTERNAL_API_TOKEN` |
| `POST` | `/api/n8n/errors` | `X-Internal-Token` must match `INTERNAL_API_TOKEN` |

Swagger UI is available at `http://127.0.0.1:8000/docs` when the backend is running. Full request/response documentation is in [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md).

### Integration status

| Integration | Required variables | Status in this repository |
| --- | --- | --- |
| n8n | `N8N_WEBHOOK_URL`, `INTERNAL_API_TOKEN`, `BACKEND_URL` | **Configured and verified locally**; no credentials in the export |
| Open-Meteo | none | **Live** |
| Gemini | `GEMINI_API_KEY`, optional `GEMINI_MODEL` | **Not configured**; returns a labelled `local_estimate` |
| Google Places | `GOOGLE_PLACES_API_KEY` | **Not configured**; returns `places: []` and `unavailable` |
| SMTP email | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` | **Not configured**; endpoint returns HTTP 503 |
| Gmail OAuth | n8n Gmail OAuth2 credential, `GMAIL_ENABLED=true` | **Not configured** |

Only describe Gemini, Google Places or email as “working” after supplying valid credentials and verifying the corresponding success path. Without keys, the project intentionally demonstrates the failure and fallback paths.

## 10. Installation on macOS

### Prerequisites

- macOS (Apple Silicon or Intel)
- Python **3.12** (recommended; some newer Python versions may not resolve every wheel)
- Node.js **18+** (Node 22 recommended)
- Git
- Docker Desktop (only for the n8n container or the full Compose stack)

### Clone and install

```bash
git clone https://github.com/Sanskarmetri/ai-travel-itinerary-generator.git
cd ai-travel-itinerary-generator

# Backend
python3.12 -m venv backend/.venv
backend/.venv/bin/python -m pip install --upgrade pip
backend/.venv/bin/pip install -r backend/requirements.txt

# Frontend
cd frontend
npm install
cd ..
```

If `python3.12` is not available via Homebrew, install it first:

```bash
brew install python@3.12
```

## 11. Environment variable setup

### Backend

```bash
cp .env.example backend/.env
```

Edit `backend/.env` and fill only the services you actually have. The minimum local configuration for the n8n path is:

```dotenv
N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/travel-itinerary
N8N_TIMEOUT_SECONDS=45
INTERNAL_API_TOKEN=replace-with-a-long-random-value
BACKEND_URL=http://127.0.0.1:8000
DATABASE_PATH=backend/data/travel.db
```

Optional integrations:

```dotenv
# Real AI generation (not configured in the submitted demo)
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash

# Optional place enrichment
GOOGLE_PLACES_API_KEY=

# Optional SMTP delivery
SMTP_HOST=
SMTP_PORT=465
SMTP_USER=
SMTP_PASSWORD=
EMAIL_FROM=
```

### Frontend

Create `frontend/.env.local`; Vite exposes only variables prefixed with `VITE_`:

```bash
cat > frontend/.env.local <<'EOF'
VITE_API_BASE_URL=http://127.0.0.1:8000
EOF
```

If you use a different backend port, change this value and restart the Vite dev server.

### n8n

For Docker Compose, copy `.env.example` to `.env` at the project root and set:

```dotenv
N8N_ENCRYPTION_KEY=replace-with-a-long-random-string
INTERNAL_API_TOKEN=replace-with-the-same-value-as-backend
N8N_BLOCK_ENV_ACCESS_IN_NODE=false
BACKEND_API_URL=http://backend:8000
```

`INTERNAL_API_TOKEN` must match in n8n and the backend. Never commit `.env` or `frontend/.env.local`; both are ignored.

## 12. How to run the application

### Terminal 1 — backend

```bash
cd ai-travel-itinerary-generator
backend/.venv/bin/python -m uvicorn app.main:app \
  --app-dir backend --host 127.0.0.1 --port 8000
```

Check:

```bash
curl http://127.0.0.1:8000/api/health
curl http://127.0.0.1:8000/api/config
```

### Terminal 2 — frontend

```bash
cd ai-travel-itinerary-generator/frontend
npm run dev
```

Open <http://localhost:5173>. Swagger is at <http://127.0.0.1:8000/docs>.

### Terminal 3 — n8n (optional but recommended)

```bash
cd ai-travel-itinerary-generator
docker compose up -d n8n
```

1. Open <http://localhost:5678>.
2. Import [`n8n/travel_itinerary_workflow.json`](n8n/travel_itinerary_workflow.json) via **Workflows → Import from File**.
3. Confirm the webhook path is `travel-itinerary`.
4. Set `INTERNAL_API_TOKEN`, `BACKEND_API_URL` and (if available) `GEMINI_API_KEY` / `GOOGLE_PLACES_API_KEY` in the n8n environment.
5. Activate the workflow.
6. Set `N8N_WEBHOOK_URL` in `backend/.env` and restart the backend.

The Compose file binds n8n to `127.0.0.1:5678` for local use. Do not expose it publicly.

### Full Docker stack

```bash
docker compose up --build
```

Services: frontend `5173`, backend `8000`, n8n `5678`. SQLite and n8n data use named volumes.

### Run the tests

```bash
cd ai-travel-itinerary-generator
backend/.venv/bin/python -m pytest tests -q
```

Expected result: **23 passed**. The frontend production build is verified with:

```bash
cd frontend
npm run build
```

### Local demo ports used for screenshots

The recorded evidence used **backend 8010** and **frontend 5180** because ports 8000/5173 were occupied on that machine. This is a local environment detail, not a code requirement. If you use those ports, update `frontend/.env.local` and `BACKEND_URL` consistently.

## 13. Screenshots and demonstration

All images below were captured from the running local services on **30 November 2026**. Full-size images are in [`submission/evidence/screenshots/`](submission/evidence/screenshots/). No fabricated screenshots are used.

### n8n workflow canvas and execution evidence

| n8n workflow canvas | n8n execution history |
| --- | --- |
| ![n8n workflow canvas](submission/evidence/screenshots/fresh_03_n8n_workflow_editor.png) | ![n8n executions](submission/evidence/screenshots/fresh_06_n8n_executions.png) |
| **Execution #18 — Coorg** | **Backend API configuration** |
| ![n8n execution 18](submission/evidence/screenshots/fresh_07_n8n_execution_18.png) | ![backend config](submission/evidence/screenshots/fresh_11_backend_config.png) |

### Frontend planner and generated Coorg itinerary

| Trip planner | Generated itinerary |
| --- | --- |
| ![React trip planner](submission/evidence/screenshots/fresh_09_frontend_planner.png) | ![Generated Coorg itinerary](submission/evidence/screenshots/fresh_10_coorg_itinerary.png) |

Additional captures: [n8n overview](submission/evidence/screenshots/fresh_01_n8n_overview.png) · [workflow list](submission/evidence/screenshots/fresh_02_n8n_workflow_list.png) · [credentials area](submission/evidence/screenshots/fresh_04_n8n_credentials.png) · [variables](submission/evidence/screenshots/fresh_05_n8n_variables.png) · [execution #19](submission/evidence/screenshots/fresh_08_n8n_execution_19.png). See [`screenshots/README.md`](screenshots/README.md) for the full gallery and descriptions.

### Demonstration video

[`submission/video/AI_Travel_Itinerary_Demo.mp4`](submission/video/AI_Travel_Itinerary_Demo.mp4) — 2:29 walkthrough of the React app, generated Coorg itinerary, FastAPI endpoints and n8n execution history. The MP4 is 1.8 MB; larger `.mov` masters and earlier takes are retained locally and excluded from Git.

### Final report

[`submission/report/final_report.pdf`](submission/report/final_report.pdf) — final corrected **25-page** report. It includes the RIT template, subject 24CIL57, faculty Hemavathi, all three students and the genuine evidence screenshots. The report audit is [`submission/report/REPORT_AUDIT.md`](submission/report/REPORT_AUDIT.md).

## 14. Project structure

```text
ai-travel-itinerary-generator/
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── frontend/                     React + Vite + Tailwind UI
│   ├── src/
│   │   ├── pages/                Home, Plan, Result, Trips, Saved, About, Settings, Shared
│   │   ├── components/           Layout, itinerary panels, budget chart, assistant
│   │   ├── api/client.js         REST client; no secrets in the browser
│   │   └── data/                 Curated destination content for the UI
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── app/
│   │   ├── main.py               FastAPI routes and error handlers
│   │   ├── config.py             Environment-driven settings (no key exposure)
│   │   ├── orchestrator.py       n8n → Gemini → local fallback pipeline
│   │   ├── gemini.py             Gemini calls and JSON parsing
│   │   ├── mock_engine.py        Deterministic labelled estimate engine
│   │   ├── optimizer.py          Budget validation and optimisation
│   │   ├── weather.py            Open-Meteo geocoding and forecast
│   │   ├── places.py             Optional Google Places
│   │   ├── pdf.py                ReportLab PDF export
│   │   ├── emailer.py            Optional SMTP delivery
│   │   └── database.py           SQLite persistence
│   ├── requirements.txt
│   └── data/                     Local SQLite data (ignored by Git)
├── n8n/
│   └── travel_itinerary_workflow.json
├── database/
│   └── schema.sql
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── N8N_WORKFLOW_GUIDE.md
│   ├── API_DOCUMENTATION.md
│   ├── TESTING_REPORT.md
│   ├── SETUP_GUIDE.md
│   └── SECURITY_AUDIT.md
├── scripts/
│   └── build_n8n_workflow.py
├── tests/                        Pytest suites and sample data
├── screenshots/                  Gallery index for genuine captures
└── submission/
    ├── README.md
    ├── FINAL_SUBMISSION_CHECKLIST.md
    ├── PHASE1_INSPECTION_CHECKLIST.md
    ├── report/
    │   ├── final_report.pdf      Final corrected 25-page report
    │   ├── final_report_v5.pdf   Byte-identical versioned copy
    │   ├── REPORT_AUDIT.md
    │   └── v5/                   LaTeX source, master template, figures and screenshots
    ├── evidence/
    │   ├── screenshots/          Fresh n8n, frontend and backend captures
    │   └── *.json                Genuine API/test transcripts
    ├── video/
    │   └── AI_Travel_Itinerary_Demo.mp4
    └── workflow/
        └── travel_itinerary_workflow.json
```

The requested `report/`, `evidence/` and `video/` assets are deliberately kept inside `submission/` so the final package is self-contained and the required path `submission/report/final_report.pdf` remains valid. They are not duplicated at the repository root.

## 15. Known limitations

- **Gemini is not configured.** The submitted demo returns `ai_source: local_estimate`; the Gemini success path has not been claimed as verified.
- **Google Places is not configured.** The workflow reports `places: not_configured` and the backend returns an empty list.
- **SMTP/email is not configured.** The email endpoint returns HTTP 503 with setup instructions.
- **Destination coverage is curated.** The local engine supports Coorg, Mysuru, Goa, Jaipur, Munnar and Hampi; other destinations are rejected honestly.
- **Costs are estimates.** Prices, availability and opening hours are not live quotes and must be verified before booking.
- **SQLite is local-first.** It is appropriate for an academic demo, not a multi-user production deployment.
- **CORS is permissive** for local development and must be restricted before deployment.
- **No authentication or rate limiting** is implemented.
- **n8n is bound to loopback** and is not hardened for public exposure.
- **The database path is visible** in the `/api/config` response and in one genuine screenshot; it is a local path, not a secret.

## 16. Future enhancements

1. Verify and document the real Gemini success path with a valid key.
2. Add Google Places results to the itinerary UI once credentials are available.
3. Replace SQLite with PostgreSQL for concurrent multi-user use.
4. Add user accounts, saved preferences and authenticated sharing.
5. Integrate live transport and hotel pricing APIs.
6. Add Google Maps directions and route optimisation.
7. Add rate limiting, request quotas and stricter CORS.
8. Deploy n8n and the API behind HTTPS with proper secret management.
9. Add Playwright end-to-end tests and visual regression checks.
10. Add accessibility and mobile-specific UI testing.
11. Add observability (structured logs, metrics, traces) for the workflow.
12. Add a reviewer feedback loop for itinerary quality.

## 17. Academic project information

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

The final report records the corrected faculty name, subject, subject code and all three students. The team-role allocation in Section 1.5 of the report is marked subject to team confirmation.

## 18. Submission package

| Deliverable | Location |
| --- | --- |
| Final corrected report (25 pages) | [`submission/report/final_report.pdf`](submission/report/final_report.pdf) |
| Versioned copy (byte-identical) | [`submission/report/final_report_v5.pdf`](submission/report/final_report_v5.pdf) |
| Report audit | [`submission/report/REPORT_AUDIT.md`](submission/report/REPORT_AUDIT.md) |
| Final submission checklist | [`submission/FINAL_SUBMISSION_CHECKLIST.md`](submission/FINAL_SUBMISSION_CHECKLIST.md) |
| Phase 1 inspection checklist | [`submission/PHASE1_INSPECTION_CHECKLIST.md`](submission/PHASE1_INSPECTION_CHECKLIST.md) |
| Genuine evidence and JSON transcripts | [`submission/evidence/`](submission/evidence/) |
| Demonstration video (2:29) | [`submission/video/AI_Travel_Itinerary_Demo.mp4`](submission/video/AI_Travel_Itinerary_Demo.mp4) |
| Published workflow export | [`submission/workflow/travel_itinerary_workflow.json`](submission/workflow/travel_itinerary_workflow.json) |
| Security audit | [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md) |
| Setup guide | [`docs/SETUP_GUIDE.md`](docs/SETUP_GUIDE.md) |
| Testing report | [`docs/TESTING_REPORT.md`](docs/TESTING_REPORT.md) |

---

Built as an academic Machine Learning Laboratory project. The implementation prioritises transparent fallbacks, structured output and evidence over exaggerated claims.
