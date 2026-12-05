import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def future_date(days_ahead: int) -> str:
    """Return a stable future date relative to the day the suite runs.

    Hard-coded dates made the original suite expire after 15 December 2026.
    Relative dates keep the validation tests meaningful over time.
    """
    return (date.today() + timedelta(days=days_ahead)).isoformat()
sys.path.insert(0, str(ROOT / "backend"))

# Use an isolated database for the test session.
os.environ["DATABASE_PATH"] = str(Path(tempfile.gettempdir()) / "wanderly_test.db")
# Keep the automated suite deterministic and independent of the live n8n demo.
os.environ["N8N_WEBHOOK_URL"] = ""
os.environ.setdefault("INTERNAL_API_TOKEN", "test-internal-token")
os.environ.setdefault("AUTH_SECRET", "test-auth-secret-not-for-production")

from app import database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    database.init_db()
    yield


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c


@pytest.fixture()
def coorg_payload():
    return {
        "starting_location": "Bengaluru",
        "destination": "Coorg",
        "travel_start_date": future_date(11),
        "duration_days": 3,
        "travellers": 2,
        "budget_inr": 5000,
        "travel_type": "Friends",
        "transportation": "Bike",
        "interests": ["Nature", "Food"],
        "accommodation": "Mid-range",
        "additional_requirements": "Avoid long treks",
    }


@pytest.fixture()
def mysuru_payload():
    return {
        "starting_location": "Bengaluru",
        "destination": "Mysuru",
        "travel_start_date": future_date(14),
        "duration_days": 2,
        "travellers": 2,
        "budget_inr": 3000,
        "travel_type": "Couple",
        "transportation": "Bus",
        "interests": ["Historical Places", "Food"],
        "accommodation": "Budget",
        "additional_requirements": "",
    }


@pytest.fixture()
def goa_payload():
    return {
        "starting_location": "Bengaluru",
        "destination": "Goa",
        "travel_start_date": future_date(16),
        "duration_days": 4,
        "travellers": 3,
        "budget_inr": 15000,
        "travel_type": "Friends",
        "transportation": "Flight",
        "interests": ["Nature", "Food", "Adventure"],
        "accommodation": "Mid-range",
        "additional_requirements": "",
    }
