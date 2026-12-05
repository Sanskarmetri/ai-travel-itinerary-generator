# Setup Guide

## Prerequisites
- macOS with Apple Silicon (also works on Linux/Windows with minor path changes)
- Node.js 18+ (Node 22 recommended)
- Python **3.12** (3.14 cannot resolve all pydantic wheels; 3.12 is verified)
- Docker Desktop for the optional n8n container

## 1. Clone/copy the project and create configuration

```bash
cd ai-travel-itinerary-generator
cp .env.example backend/.env       # optional but recommended
```

Fill in only the keys you actually have. **Never commit `.env` files.**

## 2. Backend (local, recommended for development)

```bash
python3.12 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Verify: `curl http://127.0.0.1:8000/api/health` → `{"status":"ok",...}`.
Swagger: `http://127.0.0.1:8000/docs`.

If port 8000 is occupied (as on this machine), use `--port 8010` and set `VITE_API_BASE_URL=http://127.0.0.1:8010` in `frontend/.env.local`.

## 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. If that port is occupied, run `npx vite --port 5180 --strictPort` and update `frontend/.env.local`.

Production build check: `npm run build` (output in `frontend/dist`).

## 4. Optional: n8n automation

```bash
docker compose up -d n8n
```

1. Open `http://localhost:5678`, finish first-time setup.
2. Import the compatibility workflow `n8n/travel_itinerary_workflow.json` via
   **Workflows → Import from File**. The nine modules in `n8n/workflows/` are
   optional, separate exports for maintenance and demonstration.
3. In n8n Settings → Environment (or Compose `environment`), set:
   - `GEMINI_API_KEY` (optional)
   - `INTERNAL_API_TOKEN` (same value as backend `.env`; no default)
   - `BACKEND_API_URL` (`http://backend:8000` in Compose; `http://127.0.0.1:8000` locally)
   - `GOOGLE_PLACES_API_KEY` (optional)
   - `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` (required so Code nodes can read env vars)
4. Activate the workflow and copy its webhook URL.
5. Add `N8N_WEBHOOK_URL=<webhook URL>` to `backend/.env` and restart the backend.
6. `GET /api/config` should now show `"n8n": true` and `active_mode: "n8n"`.

Email is sent by the backend SMTP integration, not by an n8n Gmail node. Set the
`SMTP_*` variables to enable it.

## 5. Optional: full Docker stack

Development stack:

```bash
docker compose up --build
```

Services: frontend `5173`, backend `8000`, n8n `5678`. SQLite and n8n data persist
in named volumes. Set `.env` before starting; Compose reads both `.env` and
`backend/.env`.

Production-style local stack:

```bash
docker compose -f docker-compose.prod.yml up --build
```

Open `http://localhost:8080`. The frontend is a static nginx image that proxies
`/api` to the non-root backend image. n8n is behind the `automation` profile and is
not published publicly. See `docs/DEPLOYMENT_AND_SECURITY.md`.

## 6. Enabling integrations

| Integration | Steps |
| --- | --- |
| Gemini (direct) | Add `GEMINI_API_KEY` to `backend/.env`, restart backend. `active_mode` becomes `gemini` unless n8n is set. |
| Gemini (n8n) | Set key in n8n environment; workflow uses `gemini-2.0-flash` by default (`GEMINI_MODEL` override). |
| Google Places | Set `GOOGLE_PLACES_API_KEY` in both backend (for direct mode) and n8n (for workflow mode). Enable Places API (New) in Google Cloud. |
| SMTP email | Set `SMTP_HOST`, `SMTP_PORT` (465 or 587), `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` in `backend/.env`. Restart backend. |
| Accounts | Set `AUTH_SECRET` to at least 16 random characters (`openssl rand -hex 32`). Registration/login stay disabled when empty. |
| Google Sheets | Optional extension only; not wired into the delivered workflow. |

## 7. Running tests

```bash
cd backend
.venv/bin/python -m pytest ../tests -q      # 53 passed
cd ../frontend
npm run build                               # production build
```

Sample request bodies are in `tests/sample_test_data.json`. Update any hard-coded
dates to future dates if you adapt them outside the relative-date fixtures.

## 8. Troubleshooting

| Problem | Fix |
| --- | --- |
| `pip` resolution error on Python 3.14 | Use Python 3.12: `python3.12 -m venv .venv`. |
| Port already in use | Change backend `--port` and frontend `--port`; update `frontend/.env.local`. |
| n8n webhook returns 404 | Workflow must be **active**; check the exact webhook path and `N8N_WEBHOOK_URL`. |
| `n8n: false` in `/api/config` | Backend reads env at startup; restart after editing `.env`. |
| Email returns 503 | SMTP variables missing; see section 6. |
| Weather unavailable | Open-Meteo unreachable; plans still generate and warn explicitly. |
| Unsupported destination error | Use Coorg, Mysuru, Goa, Jaipur, Munnar or Hampi in mock mode. |
| AI mode still mock | Check key presence via `/api/config` (booleans only); keys are never displayed. |

## 9. Verifying a working installation

```bash
curl -X POST http://127.0.0.1:8000/api/itineraries/generate \
  -H 'Content-Type: application/json' \
  -d '{"starting_location":"Bengaluru","destination":"Coorg","travel_start_date":"2026-12-15","duration_days":3,"travellers":2,"budget_inr":5000,"travel_type":"Friends","transportation":"Bike","interests":["Nature","Food"],"accommodation":"Mid-range","additional_requirements":""}'
```

Check `mode`, `warnings`, `budget_verdict.fits_budget` and `data_quality` in the response. A truthful response always distinguishes estimates from live data.
