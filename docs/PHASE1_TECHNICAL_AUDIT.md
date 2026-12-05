# Phase 1 — Technical Audit: AI Travel Companion 2.0

> **Historical baseline.** This audit records the state of the original v1
> application before the 2.0 work. Findings such as missing authentication,
> wildcard CORS and unvalidated AI output were subsequently addressed. For current
> behaviour and verified test counts, read `README.md`,
> `docs/DEPLOYMENT_AND_SECURITY.md` and `docs/TESTING_REPORT.md`. The findings below
> are intentionally retained as evidence of the starting point.

**Audit date:** 4 December 2026  
**Repository:** `Sanskarmetri/ai-travel-itinerary-generator`  
**Branch audited:** `main` at `3a97bffdd7609b53345001f19dabc01f96006f87`  
**Audit scope:** the complete local application, database schema, n8n exports, documentation, tests, environment configuration, and deployment files.

> This audit describes the system **as it exists**. It does not treat documented intent as implemented behaviour. Features that were not executed with valid third-party credentials are marked unverified.

---

## 1. Executive summary

The current application is a credible academic MVP with a polished React interface, a validated FastAPI backend, persistent SQLite storage, honest fallback behaviour, PDF export, share links, a follow-up assistant, and a genuine 30-node n8n workflow.

It is **not yet AI Travel Companion 2.0**. The largest gaps are:

1. **No machine-learning recommendation engine.** Recommendations are curated templates and deterministic arithmetic.
2. **No interactive map or route optimisation.** The UI only creates Google Maps search links.
3. **No authentication or user ownership.** Every stored itinerary is readable by any caller.
4. **No production database layer.** SQLite is accessed directly with raw `sqlite3`; there is no SQLAlchemy, Alembic, PostgreSQL option, or user/trip relational model.
5. **Gemini and Google Places are shallow and unverified.** Both integrations exist in code but have no success-path evidence, no schema-validated structured output, no retry policy, and Places has no details, coordinates, hotels, restaurants, opening hours, photos, or cache.
6. **n8n is a single monolithic workflow.** It has no modular sub-workflows, ML stage, route stage, replanning workflow, or authenticated webhook.
7. **The interface is attractive but not a premium product.** It has no destination photography, interactive map, user dashboard, editable itinerary, preference profile, notifications, or trip collaboration.
8. **Security and production readiness are incomplete.** CORS is wildcard, rate limiting is absent, no auth, no security headers, Gemini key is placed in the query string, and the deployment is development-mode Docker Compose.

The existing functionality is stable: **23 backend tests pass** and the **Vite production build succeeds** on the audit date. The correct strategy is incremental: preserve the working three-tier generation pipeline and add capabilities around it.

---

## 2. Verified baseline

| Check | Result | Evidence |
| --- | --- | --- |
| Git working tree | Clean | `git status -sb` |
| Branch | `main` tracking `origin/main` | `git status -sb` |
| Backend tests | **23 passed** | `backend/.venv/bin/python -m pytest ../tests -q` |
| Frontend production build | **Passed** (2,014 modules) | `npm run build` |
| Main JS bundle | 634.95 kB (182.24 kB gzip) | Vite output; chunk-size advisory |
| Database | SQLite WAL, local `backend/data/travel.db` | `database/schema.sql` |
| n8n export | 30 nodes, JSON-valid, connections resolve | `n8n/travel_itinerary_workflow.json` |
| Academic report | 25 pages, correct metadata | Previous publication audit |
| Secrets in publishable tree | None found | `docs/SECURITY_AUDIT.md` |

---

## 3. Existing architecture

```
Browser (React 18 + Vite 6 + Tailwind)
  |
  | JSON over /api
  v
FastAPI (single app module)
  |-- Pydantic request validation
  |-- domain validation (6 curated destinations)
  |-- weather (Open-Meteo, live)
  |-- places (Google Places Text Search, optional)
  |-- orchestrator: n8n -> direct Gemini -> deterministic local engine
  |-- budget optimiser
  |-- SQLite raw persistence
  |-- PDF (ReportLab), SMTP email, share token, assistant
  |
  +--> n8n 30-node webhook workflow -> Gemini / Places / Open-Meteo -> callback
```

### Frontend routes

| Route | Page | State |
| --- | --- | --- |
| `/` | Landing | Working |
| `/plan` | Trip planner | Working |
| `/trip/:id` | Itinerary dashboard | Working |
| `/trips` | Itinerary history | Working |
| `/saved` | Saved itineraries | Working |
| `/about` | Project description | Working |
| `/settings` | Integration status + dark mode | Working |
| `/shared/:token` | Read-only shared itinerary | Working |

### Backend endpoints

| Endpoint | State |
| --- | --- |
| `GET /api/health` | Working |
| `GET /api/config` | Working; exposes absolute database path |
| `POST /api/itineraries/generate` | Working |
| `GET /api/itineraries` | Working; returns all trips |
| `GET /api/itineraries/{id}` | Working; no ownership check |
| `POST /api/itineraries/{id}/save` | Working; no ownership check |
| `GET /api/itineraries/{id}/pdf` | Working |
| `POST /api/itineraries/{id}/email` | Implemented; unverified without SMTP |
| `POST /api/itineraries/{id}/share` | Working |
| `GET /api/shared/{token}` | Working |
| `POST /api/itineraries/{id}/assistant` | Local context working; Gemini path unverified |
| `POST /api/n8n/itineraries` | Token-protected |
| `POST /api/n8n/errors` | Token-protected |

---

## 4. Features that genuinely work

These are supported by code and executed tests or prior local verification:

1. **Planner → backend → itinerary flow** for six curated destinations: Coorg, Mysuru, Goa, Jaipur, Munnar, Hampi.
2. **Strict request validation** with Pydantic and additional domain checks (date range, duration, travellers, budget, interests).
3. **Deterministic local itinerary engine** with day-wise plans, local travel guidance, food, stays, tips, packing, alternatives, cost estimates, and explicit disclaimers.
4. **Honest budget optimisation** that recomputes totals and refuses to claim an unaffordable plan fits.
5. **Live Open-Meteo geocoding and weather** with explicit unavailability notes and current-outlook labelling beyond the forecast horizon.
6. **Three-tier generation**: n8n webhook, direct Gemini, local fallback. Every degradation is surfaced in `warnings`.
7. **SQLite persistence** of requests, itineraries, assistant messages, and workflow events.
8. **PDF export** with itinerary, budget table, and disclaimer.
9. **Share links** using random URL-safe tokens.
10. **Local-context assistant** for budget, food, stay, weather, packing, timing, and alternative questions.
11. **Optional email delivery** with a truthful `503` when SMTP is not configured.
12. **n8n workflow** with validation branches, geocoding, weather, optional Places, Gemini, budget checks, callback persistence, optional email, and error logging.
13. **Responsive dark/light interface**, accessibility labels on key controls, and production build.
14. **23 automated backend tests** and a workflow JSON integrity test.
15. **Honest integration disclosure** in README, UI settings, status banner, and API warnings.

---

## 5. Features that are incomplete or partial

| Capability | Current state | Why it is not complete |
| --- | --- | --- |
| Gemini generation | Code exists in `backend/app/gemini.py` and n8n node 18 | No valid-key success run; no strict Pydantic response model; no retry/backoff; key sent in URL |
| Google Places | Text search for tourist attractions only | No hotels/restaurants/nearby/details/opening hours/photos/place IDs/coordinates; no cache; no rate limit; unverified |
| n8n central orchestration | 30-node monolith works for the Coorg demo | Backend duplicates stage logic; no sub-workflows; no ML/route/verification/replanning stages; webhook unauthenticated |
| Budget engine | Category estimates + optimisation | No Budget/Standard/Premium/Luxury tiers, entry-ticket category, per-day view, remaining budget, or server-side alternative ranking |
| Weather | Live current/forecast and rain alternative note | Beyond-horizon dates show a current outlook rather than a labelled seasonal estimate |
| Assistant | Q&A about a saved itinerary | Cannot modify days, reorder stops, or persist a replanned itinerary |
| PDF | Functional ReportLab document | No photography, map, daily-budget summary, or premium print layout |
| UI | Clean glassmorphism, cards, charts | No destination photography, map, featured experiences, editable itinerary, profile, preferences, notifications, or genuine user dashboard |
| n8n evidence | Prior execution exists | No automated workflow validation beyond structure; no mocked failure-path tests |

---

## 6. Missing capabilities required by 2.0

1. Genuine content-based ML recommendation engine with feature extraction, encoding/similarity, weighted ranking, explanations, dataset documentation, evaluation, and tests.
2. Interactive map with markers and route polylines.
3. Geographical route ordering based on distance/time, clearly labelled as heuristic unless a real routing API is used.
4. User accounts, JWT auth, password hashing, ownership checks, protected routes, and password-reset architecture.
5. PostgreSQL support with SQLAlchemy and Alembic while preserving SQLite.
6. Expanded entities: users, preferences, destinations, trips, itinerary days, activities, places, recommendations, budget breakdowns, workflow execution records.
7. AI itinerary modification and day-level replanning.
8. Place details, restaurants, hotels, nearby search, opening hours, photographs subject to permissions, and caching.
9. Budget tiers and richer per-person/per-day/remaining calculations.
10. Premium PDF redesign with location references and optional images.
11. Notification settings and email notifications for updated/replanned trips.
12. CI, automated frontend/n8n/E2E tests, production Dockerfiles, health checks, and deployment documentation.
13. Restricted CORS, rate limiting, authenticated webhooks, security headers, request-size limits, structured logging, and sanitised errors.
14. Modular n8n workflows for request, destination research, AI generation, recommendations, budget, verification, delivery, replanning, and error management.

---

## 7. Technical debt and defects

### Backend

| Issue | Location | Impact |
| --- | --- | --- |
| All routes in one 239-line module | `backend/app/main.py` | Hard to test, version, and extend |
| Wildcard CORS | `main.py:29-35` | Any origin can call the API |
| No rate limiting or request-size limit | `main.py` | Abuse and accidental billing risk |
| No authentication/authorization | all trip routes | Any caller can read, save, email, or share every trip |
| `GET /api/itineraries` returns all trips | `main.py:81-83` | Private itineraries are exposed |
| Absolute database path in `/api/config` | `config.py:117` | Leaks local filesystem layout |
| Gemini API key in URL query string | `gemini.py:13-14`, n8n node 18 | Keys can appear in logs, proxies, and traces |
| No retry or backoff | `gemini.py`, `places.py`, `weather.py` | Transient failures immediately degrade the result |
| No structured response schema | `orchestrator.normalize` | Malformed AI data can be silently coerced |
| Raw `sqlite3` with a module-global write lock | `database.py` | No connection pooling, migrations, or PostgreSQL |
| Connection leak in `_decode` | `database.py:88-90` | Opens a connection without closing it |
| Trip list limit fixed at 100 | `database.py:110` | No pagination |
| Fixed curated destination list | `mock_engine.py`, `validation.py` | Product cannot plan arbitrary destinations |
| Duplicate weather/places work | `orchestrator.generate` and n8n | Unnecessary API calls and inconsistent data |
| `datetime.utcnow()` | `validation.py:53` | Deprecated and timezone-naive |
| Default internal token | `config.py:53` | Insecure if operator forgets to override |
| No concept of users/ownership | schema | Cannot support accounts or private history |
| No workflow execution entity | schema | n8n executions are not modelled relationally |

### Frontend

| Issue | Location | Impact |
| --- | --- | --- |
| No frontend tests | repository | Regressions are not caught |
| Static "sample" Coorg card is unlabelled | `Home.jsx:45-61` | Could be mistaken for generated output |
| Loading copy says "Asking Gemini" in mock mode | `Plan.jsx:85-90` | Slightly overstates what is happening |
| `todayISO()` uses UTC | `utils/format.js:15` | Date can be wrong near midnight in IST |
| Assistant history resets on mount | `AssistantPanel.jsx` | Stored conversation is not shown |
| No map or route visualisation | `Result.jsx`, `DayTimeline.jsx` | Missing core 2.0 capability |
| No itinerary editing/reordering | `Result.jsx` | No way to customise a generated plan |
| Settings references undefined `config.backend.python` | `Settings.jsx:37` | Renders `undefined` in runtime information |
| No profile/preferences/notifications | `Settings.jsx` | Not a user account system |
| No code splitting | Vite output | 635 kB main bundle |
| No image strategy | `destinations.js` | No premium destination photography |

### Tests

| Gap | Impact |
| --- | --- |
| Fixture dates are hard-coded to December 2026 | Suite will fail after 15 December 2026 |
| No Gemini success/retry/schema tests | AI path unverified |
| No Places mock/cache/fields tests | Places path unverified |
| No ML tests | Capability does not exist |
| No frontend component/E2E tests | UI regressions uncaught |
| No n8n execution/failure-path tests | Workflow evidence is manual only |
| No auth tests | Capability does not exist |

### DevOps

| Gap | Impact |
| --- | --- |
| Compose runs `pip install`/`npm install` at container start | Slow, non-reproducible, network-dependent |
| Frontend runs the Vite dev server | Not production deployment |
| `n8n:latest` unpinned | Import compatibility can break |
| No backend non-root user, `.dockerignore`, or production Dockerfiles | Not hardened |
| No CI pipeline | No automated build/test gate |
| No Vercel/Render/Railway/managed-Postgres deployment config | Deployment documentation incomplete |
| n8n webhook has no authentication | Internal automation endpoint is callable by anyone who can reach it |

---

## 8. Integration gaps

### Google Gemini

- Backend and n8n call the REST API directly.
- No API-key header; key is in the query string.
- No retries, timeout configuration, token-usage reporting, or schema validation.
- The current prompt is good and explicitly honest, but the response is only structurally normalised, not validated by a Pydantic model.
- No verified success-path execution.

### Google Places API (New)

- Only `places:searchText` with a tourist-attraction query.
- Field mask excludes `id`, coordinates, opening hours, photos, price level, types, and details.
- No restaurant/hotel/nearby searches.
- No cache, rate limiting, or billing guard.
- Places data is not converted into map markers or route stops.
- No verified success-path execution.

### Maps and routing

- Only Google Maps search links are generated.
- No coordinates are stored with activities.
- No map provider, markers, polylines, distance calculations, or route ordering.
- No "optimal" claim exists today, which is honest.

### Machine learning

- No ML module, dataset, model, index, evaluation, or tests.
- Mock activity selection is round-robin through curated pools.
- No calculated preference-match score or recommendation explanation.

### n8n

- Single 30-node workflow; no reusable sub-workflows.
- No webhook authentication.
- Gemini key in query string.
- Stage responsibilities overlap with FastAPI.
- No ML, route, verification, dynamic-replanning, or structured execution-log stages.
- Error Trigger logs failures, but workflow execution records are not stored relationally.

### Authentication and email

- No accounts, JWT, password hashing, protected routes, or ownership.
- SMTP code exists but is unverified.
- Email is only a manual send; no trip confirmation or replanning notification.

---

## 9. Security review

| Risk | Severity | Current state | Required action |
| --- | --- | --- | --- |
| Unauthenticated access to all trips | High | Any caller can list/read/save/email/share | Add JWT auth and ownership checks |
| Unauthenticated n8n webhook | High | Path-only webhook | Add header/signature authentication |
| Gemini key in URL | High | Query parameter | Send `x-goog-api-key` header |
| Wildcard CORS | High | `allow_origins=["*"]` | Restrict to configured origins |
| No rate limiting | High | None | Add per-IP/per-user limits |
| Default internal token | Medium | `change-me-to-a-random-secret` | Fail closed or require explicit value |
| Absolute DB path disclosure | Low | `/api/config` | Return only a logical database name |
| No security headers | Medium | None | Add CSP/HSTS/X-Content-Type-Options/Referrer-Policy |
| No request-size limit | Medium | None | Add middleware limit |
| No structured logging | Medium | Ad-hoc logs | Add request IDs and secret redaction |
| Connection leak | Low | `_decode` | Use context manager |
| n8n env access enabled | Medium | `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` | Prefer n8n credentials or a secrets provider |
| Shared links permanent | Low | No expiry/revocation | Add expiry and revoke |
| No CSRF concern yet | Low | Tokenless API | Revisit when cookie auth is added |

**No secret values were found in publishable files during the prior publication audit.** Local `.env` files remain ignored.

---

## 10. Proposed implementation plan

### Phase 1 — Audit, backup, baseline hardening

- Preserve a local backup outside Git.
- Publish this audit.
- Fix time-dependent tests and UTC date handling.
- Add baseline verification commands.
- Keep the report untouched.

### Phase 2 — Integration foundation

- Add strict itinerary response schemas and validation.
- Harden Gemini: header auth, retries, timeout, usage metadata.
- Build a reusable Places service: attractions/restaurants/hotels/nearby/details, coordinates, opening hours, ratings, photo references, cache, and billing guard.
- Keep honest fallbacks and add mocked success/failure tests.
- Move secrets to headers and document environment requirements.

### Phase 3 — ML recommendation engine

- Add a documented, versioned attraction dataset.
- Implement feature extraction and TF-IDF/cosine similarity in a standalone package.
- Add weighted preference, budget, weather, and geographical suitability scoring.
- Return calculated scores and explanations.
- Add unit tests, evaluation output, and an API endpoint.
- Integrate ranked recommendations into the itinerary dashboard.

### Phase 4 — Maps, routes, and editable days

- Add coordinates to places and activities.
- Add an interactive map with markers and route polylines.
- Add a documented nearest-neighbour route heuristic and distance/time estimates.
- Allow local reordering and persist itinerary edits through an authenticated or guest-scoped endpoint.
- Never claim optimal routing unless a real routing API is used.

### Phase 5 — Budget, PDF, and premium UI

- Add Budget/Standard/Premium/Luxury tiers and entry-ticket/miscellaneous categories.
- Add daily, per-person, remaining, and warning views.
- Redesign the landing page and results dashboard with destination photography, featured experiences, and map cards.
- Upgrade the PDF layout with daily budgets and location references.
- Add genuine profile/preferences/notifications settings when auth exists.

### Phase 6 — Authentication and PostgreSQL

- Add users, preferences, refresh/access tokens, password hashing, ownership, and protected routes.
- Add SQLAlchemy models and Alembic migrations; support SQLite and PostgreSQL.
- Preserve existing data through migration/import.
- Add auth and database tests.

### Phase 7 — Advanced n8n automation

- Decompose into reusable workflows for request, research, AI generation, recommendations, budget, verification, delivery, replanning, and errors.
- Add authenticated webhook and structured execution logging.
- Add import validation and failure-path tests.
- Preserve the existing 30-node workflow as a compatibility export.

### Phase 8 — Testing, security, and deployment

- Add frontend component/E2E tests, ML tests, Places/Gemini mocks, auth tests, workflow tests.
- Add CI, production Dockerfiles, health checks, restricted CORS, rate limiting, security headers, and secret validation.
- Add Vercel/Render/Railway/managed-Postgres documentation.
- Verify every claimed integration or label it unconfigured.

---

## 11. Files that will be modified or added

### Existing files likely to change

- `backend/app/main.py` — modular routers, auth dependencies, security middleware, versioning
- `backend/app/config.py` — CORS origins, timeouts, provider settings, validation
- `backend/app/orchestrator.py` — validated AI output, recommendation/route integration
- `backend/app/gemini.py` — header auth, retries, usage metadata, schema validation
- `backend/app/places.py` — full Places service, cache, details, categories
- `backend/app/weather.py` — seasonal-estimate labelling
- `backend/app/mock_engine.py` — richer destination/attraction data, coordinates
- `backend/app/optimizer.py` — budget tiers and richer breakdown
- `backend/app/database.py` — repository abstraction/migrations
- `backend/app/models.py` — user/preferences/trip schemas
- `backend/app/pdf.py` — premium layout
- `backend/app/emailer.py` — notifications
- `database/schema.sql` — expanded relational schema
- `n8n/travel_itinerary_workflow.json` — authenticated, modular stages
- `docker-compose.yml` — production-oriented services and health checks
- `.env.example` — new provider/security settings
- `README.md` — 2.0 architecture, setup, honest status
- `docs/API_DOCUMENTATION.md`, `docs/SYSTEM_ARCHITECTURE.md`, `docs/N8N_WORKFLOW_GUIDE.md`
- `frontend/src/App.jsx`, `Layout.jsx`, `Home.jsx`, `Plan.jsx`, `Result.jsx`, `Settings.jsx`, `Trips.jsx`, `Saved.jsx`
- `frontend/src/components/*` — map, recommendations, itinerary editor, profile
- `frontend/src/data/destinations.js` — photography and enrichment
- `frontend/package.json` — map and test dependencies
- `tests/*` — dynamic dates, new coverage

### New modules planned

```
backend/app/api/                 # versioned routers
backend/app/core/                # config, logging, security, cache
backend/app/schemas/             # request/response models
backend/app/services/            # orchestration, budget, recommendations
backend/app/integrations/        # gemini, places, weather, email
backend/app/ml/                  # dataset, feature extraction, ranking, evaluation
backend/app/database/            # SQLAlchemy models, repositories, migrations
backend/app/workflows/           # n8n client and execution records
backend/tests/                   # backend tests grouped by domain
frontend/src/components/map/     # interactive map and route layer
frontend/src/components/trips/   # itinerary editor, budget, recommendations
frontend/src/pages/dashboard/    # user dashboard/profile/preferences
frontend/src/tests/              # component and integration tests
.github/workflows/ci.yml         # CI
infra/                           # deployment configs and docs
docs/CHANGELOG.md
docs/ML_RECOMMENDATION_ENGINE.md
docs/ROUTE_OPTIMISATION.md
docs/SECURITY_REVIEW_2.0.md
```

---

## 12. Constraints and decisions for implementation

1. The academic report at `submission/report/final_report.pdf` will not be modified.
2. Existing SQLite data will not be deleted. Migrations will be additive and backed up first.
3. The three-tier generation pipeline and honest fallback semantics will be preserved.
4. Gemini, Google Places, SMTP, Gmail, and OAuth will be documented as **not configured** until a successful credentialed run is produced.
5. No fabricated ratings, reviews, opening hours, live prices, or workflow executions.
6. No optimal-route claim without a routing API.
7. No weight-based scoring will be labelled "trained ML"; the content-based engine will state exactly what it does.
8. Each phase will be independently testable and committed in reviewable increments.
9. No force-push and no deletion of existing branches/history.
10. The final report, screenshots, and demonstration video remain preserved.

---

## 13. Immediate Phase 1 actions

1. Local backup created at `submission_backup_before_v2.0/` (excluded from Git).
2. Baseline tests and production build recorded.
3. Audit published in this document.
4. Time-dependent test fixtures will be converted to relative dates.
5. UTC date handling in the frontend will be corrected.
6. A changelog and roadmap will be added.
7. Phase 2 will then begin with structured validation and hardened Gemini/Places services.
