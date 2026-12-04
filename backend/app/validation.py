"""Domain validation beyond Pydantic field checks."""
from __future__ import annotations

from datetime import date, datetime

from .mock_engine import is_supported


def validate_trip_context(payload: dict) -> list[str]:
    """Return a list of human-readable errors (empty means valid)."""
    errors: list[str] = []
    destination = str(payload.get("destination") or "").strip()
    if len(destination) < 2:
        errors.append("Destination is missing or too short.")
    elif not is_supported(destination):
        errors.append(
            f"Unsupported destination '{destination}'. Supported destinations: "
            "Coorg, Mysuru, Goa, Jaipur, Munnar, Hampi."
        )
    origin = str(payload.get("starting_location") or "").strip()
    if len(origin) < 2:
        errors.append("Starting location is missing or too short.")
    raw_date = payload.get("travel_start_date")
    try:
        start = date.fromisoformat(str(raw_date)[:10])
        if start < date.today():
            errors.append("Travel start date cannot be in the past.")
        if start > date.today().replace(year=date.today().year + 2):
            errors.append("Travel start date is too far in the future (maximum 2 years).")
    except (ValueError, TypeError):
        errors.append("Travel start date must be in YYYY-MM-DD format.")
    try:
        days = int(payload.get("duration_days", 0))
        if not 1 <= days <= 15:
            errors.append("Duration must be between 1 and 15 days.")
    except (ValueError, TypeError):
        errors.append("Duration must be an integer number of days.")
    try:
        travellers = int(payload.get("travellers", 0))
        if not 1 <= travellers <= 20:
            errors.append("Travellers must be between 1 and 20.")
    except (ValueError, TypeError):
        errors.append("Travellers must be an integer.")
    try:
        if float(payload.get("budget_inr", 0)) <= 0:
            errors.append("Budget must be greater than zero.")
    except (ValueError, TypeError):
        errors.append("Budget must be a number.")
    return errors


def timestamp() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"
