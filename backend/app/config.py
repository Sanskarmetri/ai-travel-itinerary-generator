"""Server-side configuration. Never expose secret values through the API."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BACKEND_DIR / ".env")
_load_dotenv(ROOT / ".env")


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def flag(name: str) -> bool:
    return get(name, "false").lower() in {"1", "true", "yes", "on"}


class Settings:
    """Reads environment lazily so tests can monkeypatch values."""

    @property
    def gemini_api_key(self) -> str:
        return get("GEMINI_API_KEY")

    @property
    def gemini_model(self) -> str:
        return get("GEMINI_MODEL", "gemini-2.0-flash")

    @property
    def n8n_webhook_url(self) -> str:
        return get("N8N_WEBHOOK_URL")

    @property
    def internal_api_token(self) -> str:
        return get("INTERNAL_API_TOKEN", "change-me-to-a-random-secret")

    @property
    def backend_url(self) -> str:
        return get("BACKEND_URL", "http://127.0.0.1:8000")

    @property
    def n8n_timeout(self) -> float:
        try:
            return float(get("N8N_TIMEOUT_SECONDS", "45"))
        except ValueError:
            return 45.0

    @property
    def google_places_key(self) -> str:
        return get("GOOGLE_PLACES_API_KEY")

    @property
    def database_path(self) -> Path:
        configured = get("DATABASE_PATH")
        return Path(configured) if configured else BACKEND_DIR / "data" / "travel.db"

    @property
    def smtp_host(self) -> str:
        return get("SMTP_HOST")

    @property
    def smtp_port(self) -> int:
        try:
            return int(get("SMTP_PORT", "465"))
        except ValueError:
            return 465

    @property
    def smtp_user(self) -> str:
        return get("SMTP_USER")

    @property
    def smtp_password(self) -> str:
        return get("SMTP_PASSWORD")

    @property
    def email_from(self) -> str:
        return get("EMAIL_FROM", self.smtp_user)

    @property
    def active_mode(self) -> str:
        if self.n8n_webhook_url:
            return "n8n"
        if self.gemini_api_key:
            return "gemini"
        return "mock"

    def public_config(self) -> dict:
        return {
            "services": {
                "n8n": bool(self.n8n_webhook_url),
                "gemini": bool(self.gemini_api_key),
                "weather": True,  # Open-Meteo needs no key; reachability is checked separately.
                "places": bool(self.google_places_key),
                "email": bool(self.smtp_host and self.smtp_user and self.smtp_password),
            },
            "active_mode": self.active_mode,
            "gemini_model": self.gemini_model if self.gemini_api_key else None,
            "backend": {"name": "AI Travel Itinerary API", "version": "1.0.0", "database": str(self.database_path)},
        }


settings = Settings()
