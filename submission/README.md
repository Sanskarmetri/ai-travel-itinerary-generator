# AI Travel Itinerary Generator — Webhook Pipeline

Final submission package for **Machine Learning Laboratory (24CIL57)**, faculty **Hemavathi**: Sanskar Metri (1MS24CI106), Vikas (1MS24CI139) and Srikar Vellanki (1MS24CI127), CSE (AI \& ML), Ramaiah Institute of Technology.

Public repository: <https://github.com/Sanskarmetri/ai-travel-itinerary-generator>

The canonical final report is [`report/final_report.pdf`](report/final_report.pdf) (25 pages, corrected faculty name). The versioned copy `report/final_report_v5.pdf` is byte-identical. Older report drafts and local working backups are retained on the recording machine but intentionally excluded from Git.

## 1. Project description

This project generates practical, budget-aware, day-wise travel plans from a single web form. A React frontend sends validated trip details to a FastAPI backend, which calls a published n8n workflow. The workflow validates the request, checks destination and dates, geocodes the destination, fetches live weather from Open-Meteo, checks optional Google Places configuration, invokes Gemini when configured, parses a structured itinerary, validates the budget, saves the itinerary through an internal callback, responds to the frontend and optionally sends an email. A separate error branch logs failures.

The system is deliberately honest: real integrations are labelled as real, and unavailable integrations are reported as unavailable. When Gemini is absent, the workflow returns `ai_source: "local_estimate"` with a warning; it never claims a Gemini result.

## 2. Problem statement

Manual travel planning requires the user to combine transport cost, weather, attractions, food, stay and budget from multiple sources. Unstructured AI answers can invent prices or opening hours. The project solves this by orchestrating every step in n8n, enforcing structured JSON output, validating the budget and recording every result in SQLite.

## 3. Features

- React dashboard: landing page, planner form, generated itinerary, trip history, saved trips, settings, shared view and follow-up assistant.
- FastAPI backend: strict Pydantic validation, domain checks, SQLite persistence, PDF export, share tokens and internal n8n callbacks.
- Published n8n workflow: 30 nodes, webhook path `travel-itinerary`, active workflow ID `MEbay6fZGP8J3FDb`.
- Live Open-Meteo geocoding and weather; optional Google Places; optional Gemini; optional email.
- Explicit validation errors: HTTP 400 for missing fields, HTTP 422 for invalid destination/date in n8n.
- Truthful status banner and `/api/config` booleans; no key values are exposed to the browser.

## 4. Architecture

```
React (5180) → FastAPI (8010) → n8n webhook (5678)
                    │               ├── geocoding + weather (Open-Meteo)
                    │               ├── optional Places / Gemini
                    │               ├── budget validation + save callback
                    │               └── respond + optional email
                    └── SQLite / PDF / share / assistant
```

Detailed diagrams, captions and genuine screenshots are in `report/final_report.pdf` (also copied to `report/final_report_v5.pdf`). The report includes Section 1.5, **Team Members and Responsibilities**, with the proposed role allocation marked subject to team confirmation. The XeLaTeX source built from the master template is `report/v5/main.tex`, using actual Times New Roman via `fontspec`, with `report/v5/MASTER_TEMPLATE_MAIN.tex` preserved unchanged. Freshly captured screenshots are in `report/v5/screenshots/`. Earlier drafts are preserved in `report/v4/`, `report/v3/`, `report/v2/`, `report/main.tex` and `report/supporting_tex_files/`.

## 5. Technologies

React 18, Vite, Tailwind CSS, Recharts, Lucide icons, FastAPI, Pydantic, SQLite, Uvicorn, n8n, Google Gemini API, Open-Meteo, Google Places API (optional), ReportLab, SMTP (optional), Docker, Pytest.

## 6. Installation and configuration

From the project root:

```bash
python3.12 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
```

Copy `.env.example` to `backend/.env` and set only the variables you actually have. The current demo uses these variable names: `N8N_WEBHOOK_URL`, `INTERNAL_API_TOKEN`, `BACKEND_URL`, `N8N_TIMEOUT_SECONDS`, `GEMINI_API_KEY`, `GOOGLE_PLACES_API_KEY`, `SMTP_*`. Never commit or share key values.

## 7. Running the project

Start the backend:

```bash
cd ai-travel-itinerary-generator
backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8010
```

Start the frontend in another terminal:

```bash
cd ai-travel-itinerary-generator/frontend
npm run dev -- --port 5180
```

Open:

- Frontend: `http://localhost:5180`
- Swagger: `http://127.0.0.1:8010/docs`
- n8n: `http://localhost:5678`

The n8n service is a local Docker container named `travel-n8n-test`, bound to `127.0.0.1:5678` with `N8N_SECURE_COOKIE=false` for Safari over plain HTTP. Do not expose it publicly.

## 8. Activating and testing the n8n workflow

1. Open `http://localhost:5678`.
2. Import `submission/workflow/travel_itinerary_workflow.json` (or the root `n8n/travel_itinerary_workflow.json`).
3. Activate the workflow. Confirm the Webhook node path is `travel-itinerary`.
4. Ensure `backend/.env` contains `N8N_WEBHOOK_URL=http://127.0.0.1:5678/webhook/travel-itinerary` and the same `INTERNAL_API_TOKEN` used by the n8n container.
5. Test directly:

```bash
curl -X POST http://127.0.0.1:5678/webhook/travel-itinerary \
  -H 'Content-Type: application/json' \
  -d '{"starting_location":"Bengaluru","destination":"Goa","travel_start_date":"2026-12-10","duration_days":3,"travellers":2,"budget_inr":15000,"travel_type":"Friends","transportation":"Train","interests":["Adventure","Nature","Food"],"accommodation":"Mid-range","additional_requirements":"Adventure activities and beach time"}'
```

A successful response reports `mode: n8n`. In the current environment `ai_source` is `local_estimate` because no Gemini key is configured. The verified Coorg example is execution #18, request `req_mx35f7c4xua949`, trip `it_28b01835f499`, estimated total INR 4,964.

## 9. API requirements

| Integration | Requirement | Current state |
| --- | --- | --- |
| Open-Meteo | None | Live |
| Gemini | `GEMINI_API_KEY` in n8n/backend | Not configured; labelled local estimate |
| Google Places | `GOOGLE_PLACES_API_KEY` | Not configured; node reports `not_configured` |
| Email | SMTP variables or Gmail OAuth | Not configured; endpoint returns HTTP 503 |
| Internal callback | Matching `INTERNAL_API_TOKEN` | Configured for local demo |

## 10. Known limitations

- Gemini, Google Places, Gmail and SMTP success paths were not exercised because no credentials were supplied.
- The curated destination list is limited; unsupported destinations are rejected honestly.
- The n8n UI may show first-run owner setup because no owner account was created. Workflows and execution history remain intact.
- The report's cover page and certificate show the corrected faculty name, Hemavathi.
- This is a local demo; CORS is permissive and n8n is bound to loopback only.

## 11. Submission contents

- `report/v5/main.tex` — LaTeX source built directly from the official college master template with Times New Roman and the final team-role table.
- `report/v5/MASTER_TEMPLATE_MAIN.tex` — untouched copy of the master template.
- `report/v5/screenshots/` — freshly captured n8n, frontend and backend screenshots used in the report.
- `report/final_report.pdf` — final compiled 25-page report (same content as `final_report_v5.pdf`).
- `report/REPORT_AUDIT.md` — master-template rebuild, header, screenshot balance, formatting and verification audit.
- Earlier report drafts and `submission_backup_before_v*` folders are preserved locally but excluded from the public repository to avoid duplicate/stale submissions. The final PDF is unambiguous.
- `workflow/travel_itinerary_workflow.json` — sanitized export of the active workflow, no credential values.
- `evidence/` — genuine API transcripts, fresh screenshots, `_previous/` for earlier captures and `_rejected/` for the removed ChatGPT captures.
- `video/AI_Travel_Itinerary_Demo.mp4` — recorded demonstration of the running application and n8n execution evidence; `demo_script.md` and `recording_checklist.md` are retained.
- `FINAL_SUBMISSION_CHECKLIST.md` — completion status and manual actions.
