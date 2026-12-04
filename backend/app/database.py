"""SQLite persistence layer. Each operation opens a short-lived connection."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from pathlib import Path

from .config import ROOT, settings

WRITE_LOCK = threading.Lock()


def connect() -> sqlite3.Connection:
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.database_path, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    schema = (ROOT / "database" / "schema.sql").read_text()
    with WRITE_LOCK, connect() as conn:
        conn.executescript(schema)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def save_request(payload: dict, request_id: str | None = None, source: str = "frontend") -> str:
    request_id = request_id or new_id("req")
    with WRITE_LOCK, connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO trip_requests (id, payload, source) VALUES (?, ?, ?)",
            (request_id, json.dumps(payload), source),
        )
    return request_id


def save_itinerary(record: dict) -> None:
    with WRITE_LOCK, connect() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO itineraries (
                id, request_id, destination, starting_location, duration_days, travellers,
                budget_inr, estimated_total, fits_budget, mode, ai_source, saved, share_token,
                itinerary, weather, places, data_quality, warnings
            ) VALUES (
                :id, :request_id, :destination, :starting_location, :duration_days, :travellers,
                :budget_inr, :estimated_total, :fits_budget, :mode, :ai_source, :saved, :share_token,
                :itinerary, :weather, :places, :data_quality, :warnings
            )""",
            {
                "id": record["id"],
                "request_id": record["request_id"],
                "destination": record["destination"],
                "starting_location": record["starting_location"],
                "duration_days": int(record["duration_days"]),
                "travellers": int(record["travellers"]),
                "budget_inr": float(record["budget_inr"]),
                "estimated_total": float(record["estimated_total"]),
                "fits_budget": int(bool(record["fits_budget"])),
                "mode": record["mode"],
                "ai_source": record["ai_source"],
                "saved": int(bool(record.get("saved", False))),
                "share_token": record.get("share_token"),
                "itinerary": json.dumps(record["itinerary"]),
                "weather": json.dumps(record.get("weather") or {}),
                "places": json.dumps(record.get("places") or []),
                "data_quality": json.dumps(record.get("data_quality") or {}),
                "warnings": json.dumps(record.get("warnings") or []),
            },
        )


def _decode(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    data = dict(row)
    for key in ("itinerary", "weather", "places", "data_quality", "warnings"):
        try:
            data[key] = json.loads(data[key]) if data[key] else ({} if key not in ("warnings", "places") else [])
        except (TypeError, json.JSONDecodeError):
            data[key] = [] if key in ("warnings", "places") else {}
    try:
        with connect() as conn:
            row = conn.execute(
                "SELECT payload FROM trip_requests WHERE id = ?", (data["request_id"],)
            ).fetchone()
        data["request"] = json.loads(row["payload"]) if row else {}
    except Exception:
        data["request"] = {}
    data["saved"] = bool(data["saved"])
    data["fits_budget"] = bool(data["fits_budget"])
    return data


def get_trip(trip_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM itineraries WHERE id = ?", (trip_id,)).fetchone()
    return _decode(row)


def get_trip_by_request(request_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM itineraries WHERE request_id = ? ORDER BY created_at DESC LIMIT 1", (request_id,)).fetchone()
    return _decode(row)


def list_trips(limit: int = 100) -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT * FROM itineraries ORDER BY created_at DESC, rowid DESC LIMIT ?", (limit,)).fetchall()
    return [_decode(r) for r in rows]


def toggle_saved(trip_id: str) -> bool | None:
    with WRITE_LOCK, connect() as conn:
        row = conn.execute("SELECT saved FROM itineraries WHERE id = ?", (trip_id,)).fetchone()
        if row is None:
            return None
        new_value = 0 if row["saved"] else 1
        conn.execute("UPDATE itineraries SET saved = ? WHERE id = ?", (new_value, trip_id))
        return bool(new_value)


def set_share_token(trip_id: str, token: str) -> None:
    with WRITE_LOCK, connect() as conn:
        conn.execute("UPDATE itineraries SET share_token = ? WHERE id = ?", (token, trip_id))


def get_shared(token: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM itineraries WHERE share_token = ?", (token,)).fetchone()
    return _decode(row)


def save_message(trip_id: str, role: str, message: str) -> None:
    with WRITE_LOCK, connect() as conn:
        conn.execute("INSERT INTO assistant_messages (itinerary_id, role, message) VALUES (?, ?, ?)", (trip_id, role, message))


def messages_for(trip_id: str, limit: int = 20) -> list[dict]:
    with connect() as conn:
        rows = conn.execute("SELECT role, message FROM assistant_messages WHERE itinerary_id = ? ORDER BY id DESC LIMIT ?", (trip_id, limit)).fetchall()
    return [dict(r) for r in reversed(rows)]


def log_event(request_id: str | None, event_type: str, detail: str) -> None:
    with WRITE_LOCK, connect() as conn:
        conn.execute("INSERT INTO workflow_events (request_id, event_type, detail) VALUES (?, ?, ?)", (request_id, event_type, detail[:2000]))
