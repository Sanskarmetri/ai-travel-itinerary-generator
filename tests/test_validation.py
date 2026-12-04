from app.validation import validate_trip_context
from app.models import TripRequest
from pydantic import ValidationError
import pytest


def test_valid_context(coorg_payload):
    assert validate_trip_context(coorg_payload) == []


def test_invalid_destination(coorg_payload):
    payload = {**coorg_payload, "destination": "Atlantis"}
    errors = validate_trip_context(payload)
    assert any("Unsupported destination" in e for e in errors)


def test_missing_information(coorg_payload):
    payload = {**coorg_payload}
    payload.pop("destination")
    errors = validate_trip_context(payload)
    assert any("Destination is missing" in e for e in errors)


def test_past_date_and_bad_numbers(coorg_payload):
    errors = validate_trip_context({**coorg_payload, "travel_start_date": "2020-01-01", "duration_days": 99, "budget_inr": -1})
    assert any("past" in e for e in errors)
    assert any("Duration" in e for e in errors)
    assert any("Budget" in e for e in errors)


def test_pydantic_rejects_unknown_enum(coorg_payload):
    with pytest.raises(ValidationError):
        TripRequest(**{**coorg_payload, "transportation": "Rocket"})
