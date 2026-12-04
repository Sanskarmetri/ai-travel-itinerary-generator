# Project Overview

## Title
AI-Based Travel Itinerary Generator using n8n and Generative AI

## Problem statement
Planning a trip requires comparing routes, weather, local attractions, food, accommodation and costs. Doing this manually is slow and often produces unrealistic schedules or budgets. This project automates the process with a web-based application and an n8n workflow that coordinates validation, external APIs and a generative AI model.

## Objectives
1. Build a responsive travel-planning dashboard with React, Vite, Tailwind CSS and Lucide icons.
2. Collect all trip inputs: starting location, destination, start date, days, travellers, budget (INR), travel type, transport, interests, accommodation and extra requirements.
3. Create a REST API with FastAPI, strict Pydantic validation and SQLite persistence.
4. Design an exportable n8n workflow using webhook, code, IF, HTTP Request, respond-to-webhook and Gmail nodes.
5. Engineer a Gemini system prompt that returns strictly structured JSON and respects budget, travel time, traveller count and weather.
6. Detect and correct budget mismatches without ever claiming an unaffordable plan fits.
7. Provide PDF export, email delivery, saved trips, sharing and a follow-up assistant.
8. Test all required scenarios and document the system for engineering submission.

## Scope and deliverables
| Area | Delivered |
| --- | --- |
| Frontend | Landing, planner form, itinerary dashboard, previous trips, saved trips, about, settings, shared view |
| Backend | 16 REST endpoints, validation, error handlers, SQLite schema, PDF, SMTP, sharing, assistant |
| Automation | 30-node n8n workflow JSON with error trigger and credential-free configuration |
| AI | Strict system prompt, structured JSON parsing, n8n HTTP integration and direct Gemini fallback |
| Data | Open-Meteo live weather; optional Google Places; deterministic mock engine clearly labelled |
| Testing | 22 pytest tests plus manual curl/browser verification |
| Docs | Seven required Markdown documents, sample payloads, .env.example, Docker Compose |

## Methodology
- **Phase 1–2:** environment inspection, architecture and project scaffolding.
- **Phase 3–4:** frontend components/pages and FastAPI backend with SQLite.
- **Phase 5–6:** n8n workflow JSON generated from `scripts/build_n8n_workflow.py`; Gemini prompt embedded in both n8n and backend.
- **Phase 7:** budget validation/optimization module with honest verdicts.
- **Phase 8:** Open-Meteo (live), Google Places (optional), Gmail/SMTP (optional), maps links (keyless).
- **Phase 9:** automated and manual tests, fixes for all failures.
- **Phase 10–11:** documentation and live server verification.

## Key design decision: honest fallbacks
The system implements three execution modes and labels the AI source inside each one:

1. **n8n mode** — the published n8n workflow executes the request end-to-end. `ai_source` is `"gemini"` when a key is configured in n8n, or `"local_estimate"` with an explicit warning when it is not. The backend fallback is not used when the webhook responds.
2. **gemini mode** — direct Gemini call from the backend when n8n is absent.
3. **mock mode** — deterministic local estimation engine, explicitly labelled in the UI and API (`mode: "mock"`, `ai_source: "local_mock"`).

Failures at any upper tier produce a warning string in the response instead of silently substituting or inventing data. Open-Meteo weather is real when reachable; Places, hotel availability and opening hours are never invented. The UI status banner distinguishes a real n8n execution that used a local estimate from an actual Gemini generation and from backend mock mode.

## Applications of the project
- Demonstration of low-code orchestration (n8n) with generative AI.
- Teaching example for REST API design, structured output parsing and optimistic UI states.
- Base for a commercial trip planner once real API credentials and booking integrations are added.

## Limitations
- Mock mode covers six curated Indian destinations; unsupported destinations are rejected with a clear message.
- Prices in mock mode are deterministic estimates derived from distance/accommodation models, not scraped live prices.
- Google Sheets is documented as optional but not wired as a node; the workflow persists to the project API/SQLite instead.
- Screenshots folder contains capture instructions because no desktop browser was connected in the build environment.
