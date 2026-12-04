# Screenshots and Demonstration Evidence

These are genuine captures from the running local frontend, FastAPI backend and n8n instance on **30 November 2026**. No mock-ups, AI-generated UI images or ChatGPT conversation screenshots are used.

The canonical full-size images live in [`submission/evidence/screenshots/`](../submission/evidence/screenshots/). The report uses the same images from `submission/report/v5/screenshots/`.

## n8n workflow and execution evidence

| Capture | What it shows |
| --- | --- |
| ![n8n overview](../submission/evidence/screenshots/fresh_01_n8n_overview.png) | n8n overview with production execution counts |
| ![n8n workflow list](../submission/evidence/screenshots/fresh_02_n8n_workflow_list.png) | Workflow list and published workflow version |
| ![n8n workflow canvas](../submission/evidence/screenshots/fresh_03_n8n_workflow_editor.png) | Workflow canvas for `MEbay6fZGP8J3FDb` |
| ![n8n credentials area](../submission/evidence/screenshots/fresh_04_n8n_credentials.png) | Credentials area; no credential values are shown |
| ![n8n variables](../submission/evidence/screenshots/fresh_05_n8n_variables.png) | Variables area; no secret values are shown |
| ![n8n executions](../submission/evidence/screenshots/fresh_06_n8n_executions.png) | Execution history with successful runs |
| ![n8n execution 18](../submission/evidence/screenshots/fresh_07_n8n_execution_18.png) | Execution #18 detail for the Coorg run |
| ![n8n execution 19](../submission/evidence/screenshots/fresh_08_n8n_execution_19.png) | Execution #19 detail |

## Frontend and backend evidence

| Capture | What it shows |
| --- | --- |
| ![React trip builder](../submission/evidence/screenshots/fresh_09_frontend_planner.png) | React planner with the Coorg request |
| ![Generated Coorg itinerary](../submission/evidence/screenshots/fresh_10_coorg_itinerary.png) | Generated Coorg itinerary, ₹4,964 estimate, `local_estimate` warning |
| ![Backend API configuration](../submission/evidence/screenshots/fresh_11_backend_config.png) | `/api/config` response: n8n and weather available; Gemini, Places and email unavailable |

## Demonstration video

[`submission/video/AI_Travel_Itinerary_Demo.mp4`](../submission/video/AI_Travel_Itinerary_Demo.mp4) — 2:29 narration-free walkthrough of the React app, the generated Coorg itinerary, the FastAPI endpoints and the n8n execution history. The MP4 is intentionally the only published recording; the larger `.mov` masters and earlier takes are retained locally and excluded from Git.

## Reproducing the screenshots on macOS

Start the backend and frontend as described in the [README](../README.md), then capture the views at 1440×900 or larger. The n8n captures require access to the local n8n dashboard at `http://localhost:5678`.

> Do not replace these images with fabricated mock-ups. The project's academic declaration states that every screenshot was captured from the running local services.
