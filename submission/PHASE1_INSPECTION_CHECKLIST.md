# Phase 1 — Project Inspection Checklist

Inspected: React frontend, FastAPI backend, SQLite schema/data, n8n workflow export and generator script, Docker Compose, documentation, tests, screenshots folder and live n8n database.

## Identified locations

| Area | Location |
| --- | --- |
| Frontend | `frontend/src/` (pages: Home, Plan, Result, Trips, Saved, About, Settings, Shared) |
| Backend | `backend/app/` (main, config, models, validation, orchestrator, weather, places, gemini, mock_engine, optimizer, pdf, emailer, database) |
| n8n export | `n8n/travel_itinerary_workflow.json` and generator `scripts/build_n8n_workflow.py` |
| Live n8n | Docker container `travel-n8n-test`, `http://localhost:5678`, loopback-only |
| Documentation | `README.md`, `docs/*.md`, `screenshots/README.md` |
| Tests | `tests/*.py`, `tests/sample_test_data.json` |
| Reports / templates | No `.tex` template inside project; official RIT reference located outside project (see Phase 4 note) |

## Three similarly named workflows

| Workflow ID | Active | Node count | Comparison result |
| --- | --- | --- | --- |
| `kC3A81OPHv8ImgHy` | No | 30 | Early draft; obsolete Webhook reference; no response codes |
| `S15slnJwY6cfk8gm` | No | 30 | Intermediate draft; same defect as first draft |
| `MEbay6fZGP8J3FDb` | **Yes** | 30 | **Final published version**; fixed references, response codes 400/422/200 |

None of the duplicate workflows were deleted.

## Credential and configuration inspection

- Env keys were inspected by name only; no values were printed.
- `backend/.env` contains the expected variable names for n8n, Gemini, Places and SMTP.
- `/api/config` returns booleans only: `n8n: true`, `weather: true`, `gemini: false`, `places: false`, `email: false`.
- n8n container preserves `INTERNAL_API_TOKEN`, `BACKEND_API_URL`, `N8N_ENCRYPTION_KEY`, `N8N_BLOCK_ENV_ACCESS_IN_NODE` and now `N8N_SECURE_COOKIE=false`.
- No API keys or passwords were copied into submission files.

## Component status

### Completed

- React frontend, FastAPI backend, SQLite persistence and 16 documented REST endpoints.
- n8n workflow export and published 30-node workflow with webhook path `travel-itinerary`.
- Input validation, destination/date validation, geocoding, live weather, structured generation, budget validation, save callback and frontend response.
- Error branch with HTTP 400/422 behaviour and internal error logging.
- PDF export, sharing, saved trips and assistant.
- 23 automated tests, Vite production build, live Coorg and Goa end-to-end executions.

### Incomplete / unavailable by configuration

- Gemini generation: no key; workflow returns labelled `local_estimate`.
- Google Places: no key; node returns `not_configured`.
- Email delivery: no SMTP/Gmail; endpoint returns HTTP 503 and workflow skips email.
- Authenticated full-canvas n8n screenshot: owner setup is present, so manual capture is required.
- Faculty guide name: placeholder retained in certificate/declaration.

### Broken components found and fixed earlier

- `$('Webhook')` references in post-response nodes fixed to `$('Webhook Trigger')` in both live workflow and export.
- `responseCode` moved into `options` so validation errors return HTTP 400/422 rather than 200.
- Callback-created itinerary row reused instead of duplicated when n8n calls back before the orchestrator finishes.

No further genuine code defects were found during this final review.
