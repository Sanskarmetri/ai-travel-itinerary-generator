"""Budget validation and transparent optimization."""
from __future__ import annotations

from typing import Any


def _num(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


CATEGORY_LABELS = {
    "transport": "Transport",
    "accommodation": "Stay",
    "food": "Food",
    "activities": "Activities",
    "miscellaneous": "Miscellaneous",
}


def _recompute_total(breakdown: dict) -> int:
    total = sum(_num(breakdown.get(k)) for k in ("transport", "accommodation", "food", "activities", "miscellaneous"))
    breakdown["total"] = int(round(total))
    return breakdown["total"]


def _budget_insights(itinerary: dict, request: dict) -> dict:
    """Derive transparent per-person, per-day and category-percentage metrics.

    These are arithmetic over the existing estimate. They are not live prices
    and must not be presented as booking quotes.
    """
    breakdown = itinerary.get("budget_breakdown") or {}
    total = _num(breakdown.get("total"))
    budget = _num(request.get("budget_inr"))
    travellers = max(1, int(_num(request.get("travellers")) or 1))
    days = max(1, int(_num(request.get("duration_days")) or 1))
    categories = []
    for key, label in CATEGORY_LABELS.items():
        value = _num(breakdown.get(key))
        categories.append({
            "key": key,
            "label": label,
            "amount": int(round(value)),
            "percent": round((value / total) * 100, 1) if total else 0.0,
        })
    insights = {
        "currency": "INR",
        "total": int(round(total)),
        "per_person": int(round(total / travellers)),
        "per_day": int(round(total / days)),
        "per_person_per_day": int(round(total / (travellers * days))),
        "stated_budget": int(round(budget)),
        "budget_per_person": int(round(budget / travellers)),
        "headroom": int(round(budget - total)),
        "categories": categories,
        "note": (
            "Arithmetic over the itinerary estimate. Per-person and per-day values "
            "are for planning only, not confirmed prices or availability."
        ),
    }
    itinerary["budget_insights"] = insights
    return insights


def optimize_budget(itinerary: dict, request: dict) -> dict:
    """Validate the estimate against the user's budget and try cheaper options.

    Never claims a plan fits if the recomputed total is above the budget.
    """
    budget = float(_num(request.get("budget_inr")))
    breakdown = itinerary.setdefault("budget_breakdown", {})
    for key in ("transport", "accommodation", "food", "activities", "miscellaneous"):
        breakdown[key] = int(round(_num(breakdown.get(key))))
    original_total = _recompute_total(breakdown)
    optimizations: list[dict] = []
    expensive = sorted(
        [
            {"place": a.get("place", "activity"), "estimated_cost": int(_num(a.get("estimated_cost")))}
            for day in itinerary.get("daily_itinerary", [])
            for a in day.get("activities", [])
            if _num(a.get("estimated_cost")) > 0
        ],
        key=lambda item: item["estimated_cost"],
        reverse=True,
    )[:3]

    if original_total <= 0:
        verdict = {
            "fits_budget": False,
            "original_total": 0,
            "revised_total": 0,
            "message": "No cost estimate is available, so affordability cannot be verified. This plan is NOT claimed to fit.",
            "expensive_activities": expensive,
            "recommendations": ["Configure an AI provider or use the local estimation engine to obtain costs."],
        }
        itinerary["original_estimated_total"] = 0
        itinerary["optimizations"] = []
        itinerary["budget_verdict"] = verdict
        _budget_insights(itinerary, request)
        return itinerary

    if original_total <= budget:
        verdict = {
            "fits_budget": True,
            "original_total": original_total,
            "revised_total": original_total,
            "message": f"Estimated total {original_total} is within the stated budget of {int(budget)}. These are estimates, not verified prices.",
            "expensive_activities": expensive,
            "recommendations": [],
        }
        itinerary["original_estimated_total"] = original_total
        itinerary["optimizations"] = []
        itinerary["budget_verdict"] = verdict
        _budget_insights(itinerary, request)
        return itinerary

    # Try legitimate reductions; transport is left intact because the traveller chose the mode.
    if request.get("accommodation") != "Budget" and breakdown["accommodation"] > 0:
        before = breakdown["accommodation"]
        breakdown["accommodation"] = int(round(before * 0.62))
        optimizations.append({
            "action": "Switch to budget accommodation",
            "reason": "A homestay, hostel or simple hotel can substantially reduce the stay cost.",
            "savings": before - breakdown["accommodation"],
        })

    if breakdown["activities"] > 0:
        before = breakdown["activities"]
        factor = 0.55
        breakdown["activities"] = int(round(before * factor))
        for day in itinerary.get("daily_itinerary", []):
            for activity in day.get("activities", []):
                activity["estimated_cost"] = int(round(_num(activity.get("estimated_cost")) * factor))
        optimizations.append({
            "action": "Replace paid attractions with lower-cost alternatives",
            "reason": "Free viewpoints, local markets and community activities reduce activity spend.",
            "savings": before - breakdown["activities"],
        })

    if breakdown["food"] > 0:
        before = breakdown["food"]
        breakdown["food"] = int(round(before * 0.85))
        optimizations.append({
            "action": "Eat at local eateries",
            "reason": "Simple local meals instead of tourist restaurants reduce food cost by roughly 15%.",
            "savings": before - breakdown["food"],
        })

    breakdown["miscellaneous"] = int(round(sum(breakdown[k] for k in ("transport", "accommodation", "food", "activities")) * 0.08))
    revised_total = _recompute_total(breakdown)
    fits = revised_total <= budget
    recommendations: list[str] = []
    if not fits:
        gap = revised_total - int(budget)
        recommendations = [
            f"The lowest realistic estimate is still about {gap} INR above the budget.",
            "Consider a cheaper transport mode (bus or train instead of flight), fewer paid attractions, or a shorter trip.",
            "Travel dates with lower demand may reduce accommodation cost, but confirm prices before booking.",
        ]
        if request.get("transportation") == "Flight":
            recommendations.insert(1, "Flight fares are volatile estimates; compare train or bus options and book early.")
    verdict = {
        "fits_budget": fits,
        "original_total": original_total,
        "revised_total": revised_total,
        "message": (
            f"Optimized estimate {revised_total} fits the {int(budget)} INR budget after cheaper options were applied."
            if fits else
            f"Even after optimization, estimated cost {revised_total} exceeds the {int(budget)} INR budget by about {gap} INR. This plan is NOT claimed to fit your budget."
        ),
        "expensive_activities": expensive,
        "recommendations": recommendations,
    }
    itinerary["original_estimated_total"] = original_total
    itinerary["optimizations"] = optimizations
    itinerary["budget_verdict"] = verdict
    itinerary.setdefault("alternative_activities", [])
    for item in ["Free local viewpoints", "Budget homestay instead of a premium hotel", "Local thali / set meals instead of tourist restaurants"]:
        if item not in itinerary["alternative_activities"]:
            itinerary["alternative_activities"].append(item)
    _budget_insights(itinerary, request)
    return itinerary
