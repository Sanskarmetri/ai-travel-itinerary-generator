from app.mock_engine import build_itinerary
from app.optimizer import optimize_budget


def test_optimize_coorg_fits_after_cheaper_options(coorg_payload):
    itinerary = build_itinerary(coorg_payload)
    original = itinerary["budget_breakdown"]["total"]
    optimized = optimize_budget(itinerary, coorg_payload)
    verdict = optimized["budget_verdict"]
    assert original > coorg_payload["budget_inr"]
    assert verdict["original_total"] == original
    assert verdict["fits_budget"] is True
    assert optimized["budget_breakdown"]["total"] <= coorg_payload["budget_inr"]
    assert len(optimized["optimizations"]) >= 2
    assert optimized["budget_breakdown"]["total"] == sum(
        optimized["budget_breakdown"][k] for k in ("transport", "accommodation", "food", "activities", "miscellaneous")
    )


def test_goa_flight_remains_over_budget(goa_payload):
    itinerary = optimize_budget(build_itinerary(goa_payload), goa_payload)
    verdict = itinerary["budget_verdict"]
    assert verdict["fits_budget"] is False
    assert verdict["revised_total"] > goa_payload["budget_inr"]
    assert "NOT claimed" in verdict["message"]
    assert len(verdict["recommendations"]) >= 2
    assert verdict["expensive_activities"]


def test_zero_estimate_never_claims_budget_fits(coorg_payload):
    itinerary = build_itinerary(coorg_payload)
    itinerary["budget_breakdown"] = {k: 0 for k in ("transport", "accommodation", "food", "activities", "miscellaneous", "total")}
    result = optimize_budget(itinerary, coorg_payload)
    assert result["budget_verdict"]["fits_budget"] is False
    assert "cannot be verified" in result["budget_verdict"]["message"]


def test_already_affordable_plan_is_not_changed(mysuru_payload):
    payload = {**mysuru_payload, "budget_inr": 100000}
    itinerary = build_itinerary(payload)
    before = dict(itinerary["budget_breakdown"])
    result = optimize_budget(itinerary, payload)
    assert result["budget_verdict"]["fits_budget"] is True
    assert result["budget_breakdown"] == before
    assert result["optimizations"] == []


def test_budget_insights_are_transparent_arithmetic(coorg_payload):
    itinerary = optimize_budget(build_itinerary(coorg_payload), coorg_payload)
    insights = itinerary["budget_insights"]
    total = itinerary["budget_breakdown"]["total"]
    assert insights["total"] == total
    assert insights["per_person"] == round(total / coorg_payload["travellers"])
    assert insights["per_day"] == round(total / coorg_payload["duration_days"])
    assert insights["headroom"] == round(coorg_payload["budget_inr"] - total)
    assert sum(item["amount"] for item in insights["categories"]) == total
    assert all(0 <= item["percent"] <= 100 for item in insights["categories"])
    assert "not confirmed" in insights["note"]
