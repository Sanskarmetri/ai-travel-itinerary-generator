# Submission Evidence

Active screenshots in this folder were freshly captured on 30 November 2026 from the running local frontend, backend and n8n services. No fabricated evidence is used in the report.

## Fresh screenshots used in the final report

| File | Evidence |
| --- | --- |
| `fresh_01_n8n_overview.png` | n8n overview with production executions |
| `fresh_02_n8n_workflow_list.png` | Three similarly named workflows, published version visible |
| `fresh_03_n8n_workflow_editor.png` | Editor for workflow `MEbay6fZGP8J3FDb` |
| `fresh_04_n8n_credentials.png` | Credentials area; no credentials exposed |
| `fresh_05_n8n_variables.png` | Variables area |
| `fresh_06_n8n_executions.png` | Executions list with successes |
| `fresh_07_n8n_execution_18.png` | Execution \#18 detail, `ID#18` |
| `fresh_08_n8n_execution_19.png` | Execution \#19 detail, `ID#19` |
| `fresh_09_frontend_planner.png` | React trip builder with Coorg |
| `fresh_10_coorg_itinerary.png` | Coorg result for execution \#18, INR 4,964, `local_estimate` |
| `fresh_11_backend_config.png` | `/api/config`: n8n/weather true, Gemini/Places/email false |

## Other evidence files

- `test_goa_request.json` and `test_goa_backend_response.json` — genuine Goa webhook test.
- `n8n_execution_19_node_summary.json` — node summary from execution \#19.
- `error_missing_field.json` — real HTTP 400.
- `error_invalid_destination.json` — real HTTP 422.
- `email_not_configured.json` — real HTTP 503.

## Archived and rejected folders

- `screenshots/_previous/` — earlier active screenshots, replaced by the fresh set above.
- `screenshots/_rejected/` — four confirmed ChatGPT conversation screenshots, never used as project evidence.

Node-level n8n screenshots still require owner authentication and exact filenames are listed in `report/REPORT_AUDIT.md`.
