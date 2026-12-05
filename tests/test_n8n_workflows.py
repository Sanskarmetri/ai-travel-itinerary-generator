"""Static validation of the exported n8n workflows."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / "n8n" / "workflows"

EXPECTED = {
    "01_request_intake.json",
    "02_research_weather_places.json",
    "03_itinerary_generation.json",
    "04_recommendations.json",
    "05_budget_validation.json",
    "06_quality_verification.json",
    "07_delivery.json",
    "08_replanning.json",
    "09_error_management.json",
}


def _load(path: Path) -> dict:
    return json.loads(path.read_text())


def test_all_modular_exports_exist_and_are_valid_json():
    assert {path.name for path in WORKFLOWS.glob("*.json")} == EXPECTED
    for path in WORKFLOWS.glob("*.json"):
        data = _load(path)
        assert data["name"]
        assert data["nodes"]
        names = [node["name"] for node in data["nodes"]]
        assert len(names) == len(set(names)), f"duplicate node names in {path.name}"
        for source, output in data["connections"].items():
            assert source in names, f"unknown connection source {source} in {path.name}"
            for branch in output["main"]:
                for target in branch:
                    assert target["node"] in names, f"unknown target in {path.name}"


def test_modular_exports_cover_every_requested_stage():
    names = " ".join(_load(path)["name"].lower() for path in WORKFLOWS.glob("*.json"))
    for stage in (
        "request",
        "research",
        "generation",
        "recommendations",
        "budget",
        "verification",
        "delivery",
        "replanning",
        "error",
    ):
        assert stage in names, f"missing n8n module for {stage}"


def test_compatibility_workflow_still_has_its_full_pipeline():
    data = _load(ROOT / "n8n" / "travel_itinerary_workflow.json")
    assert len(data["nodes"]) >= 30
    names = {node["name"] for node in data["nodes"]}
    for required in ("Webhook Trigger", "Gemini AI Agent", "Budget Validation", "Save Itinerary", "Error Trigger"):
        assert required in names


def test_exports_do_not_commit_private_keys():
    forbidden = ("AIzaSy", "BEGIN PRIVATE KEY", "sk-proj-")
    for path in [WORKFLOWS / name for name in EXPECTED] + [ROOT / "n8n" / "travel_itinerary_workflow.json"]:
        text = path.read_text()
        assert not any(secret in text for secret in forbidden), f"possible secret in {path.name}"
