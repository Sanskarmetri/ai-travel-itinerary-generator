# AI Travel Companion 2.0 — Modular n8n Workflows

The original 30-node `../travel_itinerary_workflow.json` remains the compatibility
pipeline imported by the desktop demo. This folder contains smaller, independently
importable workflows with the same responsibilities split apart for maintenance,
testing and replanning.

| Export | Responsibility | Trigger | Main output |
| --- | --- | --- | --- |
| `01_request_intake.json` | Validate and normalise a trip request before any paid API call | Webhook `POST /webhook/travel-v2/intake` | `{ valid, errors, request }` |
| `02_research_weather_places.json` | Geocode a destination, fetch Open-Meteo weather and optional Google Places results | Execute Workflow | `{ coordinates, weather, places, warnings }` |
| `03_itinerary_generation.json` | Build a prompt and call Gemini with JSON response mode | Execute Workflow | `{ itinerary, ai_source, mode }` |
| `04_recommendations.json` | Call the backend's independently testable recommendation endpoint | Execute Workflow | `{ recommendations, model, note }` |
| `05_budget_validation.json` | Compute category totals, budget fit and per-person/per-day insight | Execute Workflow | `{ budget_verdict, budget_insights }` |
| `06_quality_verification.json` | Check required fields, activities, coordinates and source coverage | Execute Workflow | `{ valid, errors, warnings, data_quality }` |
| `07_delivery.json` | Save through the protected internal callback and optionally email the PDF | Execute Workflow | `{ status, itinerary_id, email_requested }` |
| `08_replanning.json` | Load an existing trip, merge requested changes and generate a revised plan | Webhook `POST /webhook/travel-v2/replan` | `{ source_trip_id, revised_trip }` |
| `09_error_management.json` | Persist sanitised workflow errors through the protected callback | Error Trigger | Logged event |

## Environment used by the exports

Set these in the n8n process environment (not in a committed `.env` file):

| Variable | Required | Purpose |
| --- | --- | --- |
| `BACKEND_API_URL` | Yes for modules 02, 04, 07, 08, 09 | Backend origin, default `http://127.0.0.1:8000` |
| `INTERNAL_API_TOKEN` | Yes for modules 07 and 09 | Shared fail-closed token for n8n → backend callbacks |
| `GEMINI_API_KEY` | For module 03 | Google AI Studio key |
| `GEMINI_MODEL` | No | Defaults to `gemini-2.0-flash` |
| `GOOGLE_PLACES_API_KEY` | No | Enables Places enrichment in module 02 |

The backend and n8n must share the same `INTERNAL_API_TOKEN`. Never expose n8n
publicly; place it behind localhost or a protected network. The callback routes
reject missing or incorrect tokens rather than falling back to anonymous writes.

## Importing

1. In n8n, choose **Workflows → Import from file** for each export.
2. Configure the environment variables above and restart n8n.
3. Import `../travel_itinerary_workflow.json` if you want the single-workflow
   compatibility pipeline used by the course demo.
4. For composition, call a module with an **Execute Workflow** node, or call the
   webhook modules directly. Module 01 is a webhook while the others consume and
   return JSON through the Execute Workflow trigger.

## Honest boundaries

- Module 02 does not invent coordinates if geocoding fails; it returns `null`
  coordinates and a warning.
- Module 03 does not silently fabricate a Gemini response. Without a key it
  returns an error object, and the compatibility workflow may use its labelled
  local fallback.
- Module 05 performs arithmetic over the estimate; it is not a booking quote.
- Module 08 creates a **new revised itinerary**. It does not claim to mutate the
  original record in place.
- Module 09 sanitises and truncates error text before storage.

## Regenerating the exports

The JSON files are deterministic and can be rebuilt from source:

```bash
python3 n8n/build_modular_workflows.py
```

Run the JSON validation used by the test suite:

```bash
python3 - <<'PY'
import json, pathlib
for path in pathlib.Path("n8n/workflows").glob("*.json"):
    data = json.loads(path.read_text())
    names = [node["name"] for node in data["nodes"]]
    assert len(names) == len(set(names)), f"duplicate node names in {path}"
    for source, outputs in data["connections"].items():
        assert source in names, f"unknown source in {path}"
        for branch in outputs["main"]:
            for target in branch:
                assert target["node"] in names, f"unknown target in {path}"
print("n8n workflow exports valid")
PY
```
