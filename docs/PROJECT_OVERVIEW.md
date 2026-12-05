# Project Overview

## Title
**Wanderly 2.0 — AI Travel Companion**

Originally submitted as *AI-Based Travel Itinerary Generator using n8n and Generative AI*.

## Problem statement
Planning a trip requires comparing destinations, weather, attractions, food,
accommodation, travel time and cost. Doing this manually is slow and often produces
unrealistic schedules or budgets. This project turns a short trip brief into a
validated, day-wise plan with transparent estimates, an interactive map, explainable
recommendations and optional account storage.

## Objectives
1. Build a premium responsive interface with React, Vite, Tailwind CSS, Lucide and Leaflet.
2. Collect origin, destination, dates, duration, travellers, budget (INR), travel
   type, transport, interests, accommodation and additional requirements.
3. Expose a documented FastAPI REST API with Pydantic/domain validation, SQLite
   persistence and optional accounts.
4. Provide an exportable 30-node n8n compatibility workflow plus nine modular
   workflow exports for intake, research, generation, recommendations, budget,
   verification, delivery, replanning and error handling.
5. Engineer a Gemini prompt that requests strictly structured JSON and respects
   budget, travel time, traveller count and weather.
6. Never claim an unaffordable plan fits; recompute category totals and show the
   actual fit verdict.
7. Provide weather-aware planning, interactive maps, PDF export, email delivery,
   saved trips, sharing, replanning and a follow-up assistant.
8. Add explainable content-based recommendations with an offline evaluation.
9. Test the system, document limitations honestly and preserve the academic report,
   screenshots, video and workflow evidence.

## Scope and deliverables

| Area | Delivered |
| --- | --- |
| Frontend | Landing page, advanced planner, itinerary dashboard, companion dashboard, trips, saved trips, login, settings, about and shared view |
| Backend | 19 REST endpoints across auth, itineraries, recommendations, health/config and n8n callbacks; modular routers; structured errors |
| Automation | Original 30-node compatibility workflow + nine modular n8n exports |
| AI | Strict prompt, structured JSON parsing, n8n path, direct Gemini fallback and labelled local engine |
| ML | TF-IDF/cosine ranker over 42 attractions in six destinations, component scores, reasons and offline evaluation |
| Data | Live Open-Meteo weather, optional Google Places, SQLite WAL persistence, optional account ownership |
| Delivery | ReportLab PDF, share links, SMTP email when configured, production-style Docker images and nginx |
| Testing | 53 pytest cases, frontend production build, static n8n validation, database-migration check and local HTTP smoke test |
| Docs | README, architecture, API, deployment/security, testing, ML evaluation and technical audit |

## Methodology

- **Audit and baseline:** inspected the working v1 application, identified real
  integration gaps and preserved the report/screenshots/video/demo evidence.
- **Validation and AI hardening:** structured itinerary schema, Gemini retries and
  timeouts, Places service, restricted CORS, security headers and fail-closed n8n
  callbacks.
- **ML and maps:** content-based recommendation engine, offline evaluation, route
  heuristic, Leaflet map and recommendation API/UI.
- **2.0 product work:** landing page, companion dashboard, advanced planner,
  enriched budgets, richer PDF, optional accounts and per-account trip isolation.
- **Orchestration and delivery:** modular API routers, real replanning, nine n8n
  modules, production Dockerfiles, CI and updated documentation.

## Key design decision: honest fallbacks

The system implements three generation tiers and records which one actually ran:

1. **n8n mode** — the webhook workflow executes the request. `ai_source` is
   `"gemini"` only when a key is configured in n8n; otherwise it returns a labelled
   local estimate with an explicit warning.
2. **Gemini mode** — direct backend call when n8n is absent and a key exists.
3. **Local mode** — deterministic estimation engine, labelled `mode: "mock"` and
   `ai_source: "local_mock"`.

Failures at any upper tier append a warning instead of silently inventing data.
Open-Meteo weather is live when reachable. Google Places, hotel availability,
opening hours and prices are not invented. The UI banner distinguishes genuine
n8n execution, Gemini generation and local estimation.

Route distances are straight-line Haversine × 1.25 heuristics with no live traffic
or turn-by-turn routing. Recommendation metrics come from a small synthetic
evaluation with editorial labels, not real-user behaviour.

## Applications of the project
- Demonstration of low-code orchestration (n8n) with generative AI.
- Teaching example for REST API design, structured output parsing, account
  isolation, explainable ML and honest integration states.
- Base for a commercial trip planner once live booking, pricing and routing APIs
  are added.

## Limitations
- The local engine covers six curated Indian destinations; unsupported destinations
  are rejected with a clear message.
- Prices are deterministic estimates, not live quotes.
- Gemini, Google Places and SMTP are not configured in the submitted environment;
  their success paths are not claimed as live-verified.
- The modular n8n exports are statically validated, not claimed as live-executed.
- SQLite is single-node; PostgreSQL is documented future work for multiple replicas.
- No email verification, password reset, OAuth, refresh-token rotation or general
  rate limiting yet.
- Screenshots and the demonstration video are the genuine v1 captures; the 2.0 UI
  is covered by tests and the production build, not by fabricated new screenshots.
