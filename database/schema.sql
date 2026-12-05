-- AI Travel Itinerary Generator — SQLite schema
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS trip_requests (
    id          TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    payload     TEXT NOT NULL,
    source      TEXT NOT NULL DEFAULT 'frontend'
);

CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    name          TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

CREATE TABLE IF NOT EXISTS itineraries (
    id              TEXT PRIMARY KEY,
    request_id      TEXT NOT NULL REFERENCES trip_requests(id) ON DELETE CASCADE,
    user_id         TEXT REFERENCES users(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    destination     TEXT NOT NULL,
    starting_location TEXT NOT NULL,
    duration_days   INTEGER NOT NULL,
    travellers      INTEGER NOT NULL,
    budget_inr      REAL NOT NULL,
    estimated_total REAL NOT NULL,
    fits_budget     INTEGER NOT NULL DEFAULT 0,
    mode            TEXT NOT NULL,
    ai_source       TEXT NOT NULL,
    saved           INTEGER NOT NULL DEFAULT 0,
    share_token     TEXT,
    itinerary       TEXT NOT NULL,
    weather         TEXT,
    places          TEXT,
    data_quality    TEXT,
    warnings        TEXT
);

CREATE INDEX IF NOT EXISTS idx_itineraries_created ON itineraries(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_itineraries_saved ON itineraries(saved);
CREATE INDEX IF NOT EXISTS idx_itineraries_share ON itineraries(share_token);
CREATE INDEX IF NOT EXISTS idx_itineraries_request ON itineraries(request_id);

CREATE TABLE IF NOT EXISTS assistant_messages (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    itinerary_id TEXT NOT NULL REFERENCES itineraries(id) ON DELETE CASCADE,
    role         TEXT NOT NULL,
    message      TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_assistant_messages_trip ON assistant_messages(itinerary_id, id);

CREATE TABLE IF NOT EXISTS workflow_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id  TEXT,
    event_type  TEXT NOT NULL,
    detail      TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_workflow_events_request ON workflow_events(request_id, id);
CREATE INDEX IF NOT EXISTS idx_workflow_events_created ON workflow_events(created_at DESC);
