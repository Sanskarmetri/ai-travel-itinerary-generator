# Testing Report

## AI Travel Companion 2.0 verification — 5 December 2026

```bash
cd backend && .venv/bin/python -m pytest ../tests -q
# 53 passed, 1 deprecation warning
cd frontend && npm run build
# production build passed
```

New coverage in this verification pass:

| Area | Verification |
| --- | --- |
| Authentication | Registration, login, `/me`, invalid token rejection and cross-account isolation |
| Generated trip ownership | Authenticated trips hidden from anonymous callers and other accounts |
| Recommendations | Standalone endpoint, TF-IDF ranking, component scores and reasons |
| Route optimisation | Coordinate-bearing stops, reordering and honest `422` when a route cannot be estimated |
| Replanning | Revised plan creation, original preserved, budget/additional-requirement merge |
| Budget insight | Per-person, per-day, headroom and category percentages |
| n8n callbacks | Fail-closed internal token on save and error routes |
| Modular n8n exports | JSON shape, unique names, valid connections, stage coverage and secret scan |
| Database migration | Additive `user_id` migration against a copy of the existing 15-row database |
| Frontend build | Lazy-loaded map/budget panels; main JS about 292 kB |

No live Gemini, Places or SMTP success path was re-verified in this pass because
valid credentials were still absent. The modular n8n exports are statically
validated, not claimed as live-executed. The historical execution evidence below
refers to the original compatibility workflow.

An additional local HTTP smoke test was run against a real Uvicorn server on an
isolated temporary database. It verified `/api/health`, standalone
recommendations, anonymous generation, account registration, account-owned
generation, route optimisation, replanning and share-link redaction (no
`user_id`, `share_token` or request email exposed). The response used the labelled
local mode and live Open-Meteo weather; it did not claim Gemini/Places success.


## Test environment
- Date: 30 November 2026
- macOS, Apple Silicon; Node v26.10.0, Python 3.12.4 (venv), Docker 29.8.0
- Backend: `http://127.0.0.1:8010` (port 8000 was occupied by an unrelated process)
- Frontend: `http://localhost:5180` (port 5173 was occupied by an unrelated project)
- AI credentials: **absent** — Gemini/n8n failure paths deliberately tested
- Weather: **live** Open-Meteo API reachable

## Automated test command and result

```bash
cd ai-travel-itinerary-generator/backend
.venv/bin/python -m pytest ../tests -q
```

**Result: 23 passed, 1 deprecation warning (Starlette TestClient) in ~24 s.**

| Test file | Cases | What it verifies |
| --- | --- | --- |
| `test_validation.py` | 5 | Valid context, invalid/missing destination, past date, bad numbers, invalid enum |
| `test_optimizer.py` | 4 | Coorg optimization fits, Goa flight remains over budget, zero estimates never claim a fit, affordable plan unchanged |
| `test_api.py` | 9 | Health/config secrecy, Coorg/Mysuru/Goa generation, insufficient budget, invalid/missing input, save/PDF/share/assistant, SMTP-not-configured |
| `test_fallbacks.py` | 4 | Gemini unavailable, n8n unavailable, weather unavailable disclosure, n8n token protection |
| `test_workflow_json.py` | 1 | Workflow node/connection integrity, prompt rules, env-based keys, no hardcoded key |

## Required scenarios

### Test 1 — Bengaluru → Coorg, 3 days, ₹5,000, 2 travellers, bike
- **Status:** PASS
- API returned `mode: mock`, 3 daily plans, original estimate ₹7,970.
- Optimizer downgraded stay to a budget homestay, replaced paid attractions, reduced food cost, and recomputed **₹4,561 (fits budget: true)**.
- Weather retrieved from Open-Meteo (Madikeri, partly cloudy). Because the requested date was beyond the 16-day forecast horizon, the response carried an explicit note that the current outlook was shown instead.

### Test 2 — Bengaluru → Mysuru, 2 days, ₹3,000, 2 travellers, bus
- **Status:** PASS
- 2 daily plans; revised estimate **₹2,729**, `fits_budget: true`.
- Historical-place interests produced palace/fort/market activities with local travel times.

### Test 3 — Bengaluru → Goa, 4 days, ₹15,000, 3 travellers, flight
- **Status:** PASS (honest budget failure)
- 4 daily plans; revised estimate **≈₹22,068** against ₹15,000.
- `fits_budget: false`, message explicitly says the plan is **NOT claimed to fit**, with recommendations to change transport, reduce paid activities or shorten the trip.
- Flight and accommodation dominate the estimate; no false affordability claim is made.

### Test 4 — Insufficient budget
- **Status:** PASS
- Coorg with ₹500 budget returned `fits_budget: false`, full itinerary, cheaper alternatives and recommendations.

### Test 5 — Invalid destination or missing information
- **Status:** PASS
- `destination: "Atlantis"` → HTTP 422 with supported destination list.
- Missing `travellers` → HTTP 422 with Pydantic field error.
- n8n workflow additionally returns HTTP 400 for missing fields and HTTP 422 for invalid destination/date.

### Test 6 — Gemini API unavailable
- **Status:** PASS
- Simulated with an invalid `GEMINI_API_KEY`. Backend returned `mode: mock` and warning: "Gemini API unavailable (...); used local fallback."
- No fabricated AI response; UI StatusBanner shows mock mode.

### Test 7 — n8n webhook unavailable
- **Status:** PASS
- Simulated with `N8N_WEBHOOK_URL=http://127.0.0.1:9/webhook/missing`. Backend returned `mode: mock` with "n8n webhook unavailable ... used local fallback."
- When Gemini is configured, the pipeline would use direct Gemini before mock; this was verified by code path and fallback ordering tests.

## Additional verifications
- `GET /api/config` contains only booleans; no key values (`test_health_and_config`).
- `/api/n8n/itineraries` rejects requests without the shared token (`401`) and accepts valid callbacks (`200`).
- PDF endpoint returns `%PDF` bytes; share token resolves to the same itinerary; assistant answer includes "estimate".
- Email endpoint returns `503` with setup instructions because SMTP is unconfigured.
- `npm run build` succeeds (Vite 6, 2,014 modules; chunk-size advisory only).
- Live API and frontend servers responded successfully; a real Coorg generation request returned valid JSON with weather and warnings.
- `docker compose config --quiet` validates the Compose file.
- **Live n8n end-to-end verification (30 November 2026):** `backend/.env` now sets `N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/travel-itinerary` (the exact path from the workflow JSON) and a local-only `INTERNAL_API_TOKEN` matching the n8n container (value not reproduced here). The published workflow (`MEbay6fZGP8J3FDb`) was exercised through FastAPI with Bengaluru → Coorg, 3 days, 2 travellers, ₹5,000. The response was `mode: n8n`, `ai_source: local_estimate`, `weather.available: true` (live Open-Meteo), 3 daily plans, total ₹4,307 with `fits_budget: true`, and an explicit Gemini-not-configured warning. n8n execution history showed a **successful webhook execution** (no error sub-execution), and the backend logged both `n8n_save` and `generation_complete` for the same `request_id`. One itinerary row was stored for the request. A broken `$('Webhook')` reference in the post-response email node (which marked the main execution as failed) and the error-log request ID extraction were fixed in both the workflow JSON and its generator script. A second defect was fixed in the same pass: `responseCode` was at the wrong level in Respond to Webhook nodes, so validation failures returned HTTP 200; it now sits in `options.responseCode` and direct tests return HTTP **400** for a missing field and HTTP **422** for an unsupported destination. The final successful demo execution is n8n execution **#17** (`request_id=req_e9b384cc7bb7`, trip `it_fa1d07c82788`).

## Known test limitations
- Real Gemini, Google Places, Gmail and SMTP calls were not executed because no credentials were supplied; only their explicit unconfigured/failure paths were tested.
- UI and n8n screenshots were captured separately from the running local services on 30 November 2026 and are stored in `submission/evidence/screenshots/`; see `screenshots/README.md` for the gallery and capture notes.
