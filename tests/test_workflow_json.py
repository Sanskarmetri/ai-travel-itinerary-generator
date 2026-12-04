import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_workflow_json_structure():
    workflow = json.loads((ROOT / "n8n" / "travel_itinerary_workflow.json").read_text())
    names = [n["name"] for n in workflow["nodes"]]
    assert len(names) == len(set(names))
    for expected in ("Webhook Trigger", "Validate User Input", "Fetch Weather Information", "Gemini AI Agent",
                     "Budget Validation", "Format Travel Plan", "Save Itinerary", "Respond to Frontend", "Send Email (optional)"):
        assert expected in names
    for source, branches in workflow["connections"].items():
        assert source in names
        for output in branches["main"]:
            for target in output:
                assert target["node"] in names
    source_text = json.dumps(workflow)
    assert "never invent weather conditions" in source_text.lower()
    assert "$env.GEMINI_API_KEY" in source_text
    assert "$env.INTERNAL_API_TOKEN" in source_text
    assert "AIza" not in source_text  # no hardcoded API key
    assert "x-goog-api-key" in source_text
    assert "generateContent?key=" not in source_text
