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
    def gemini_timeout(self) -> float:
        try:
            return float(get("GEMINI_TIMEOUT_SECONDS", "60"))
        except ValueError:
            return 60.0

    @property
    def gemini_max_retries(self) -> int:
        try:
            return max(0, min(5, int(get("GEMINI_MAX_RETRIES", "2"))))
        except ValueError:
            return 2

    @property
    def gemini_retry_backoff(self) -> float:
        try:
            return max(0.0, min(10.0, float(get("GEMINI_RETRY_BACKOFF_SECONDS", "1.25"))))
        except ValueError:
            return 1.25

    @property
    def n8n_webhook_url(self) -> str:
        return get("N8N_WEBHOOK_URL")

    @property
    def internal_api_token(self) -> str:
        # Deliberately no insecure default. Internal callbacks fail closed when
        # the operator has not configured a shared secret.
        return get("INTERNAL_API_TOKEN")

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
    def places_timeout(self) -> float:
        try:
            return max(1.0, min(30.0, float(get("PLACES_TIMEOUT_SECONDS", "8"))))
        except ValueError:
            return 8.0

    @property
    def places_cache_ttl(self) -> int:
        try:
            return max(0, min(86_400, int(get("PLACES_CACHE_TTL_SECONDS", "900"))))
        except ValueError:
            return 900

    @property
    def places_rate_limit_per_minute(self) -> int:
        try:
            return max(1, min(600, int(get("PLACES_RATE_LIMIT_PER_MINUTE", "60"))))
        except ValueError:
            return 60

    @property
    def places_categories(self) -> list[str]:
        raw = get("PLACES_CATEGORIES", "attractions")
        allowed = {"attractions", "restaurants", "hotels"}
        values = [v.strip().lower() for v in raw.split(",") if v.strip()]
        return [v for v in values if v in allowed] or ["attractions"]

    @property
    def auth_secret(self) -> str:
        # No insecure fallback. Auth endpoints fail closed until an operator
        # sets a long random secret (for example: openssl rand -hex 32).
        return get("AUTH_SECRET")

    @property
    def auth_token_ttl_hours(self) -> int:
        try:
            return max(1, min(720, int(get("AUTH_TOKEN_TTL_HOURS", "168"))))
        except ValueError:
            return 168

    @property
    def auth_enabled(self) -> bool:
        # Short secrets are treated as unconfigured rather than silently weak.
        return len(self.auth_secret) >= 16

    @property
    def cors_origins(self) -> list[str]:
        raw = get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5180,http://127.0.0.1:5180")
        values = [v.strip() for v in raw.split(",") if v.strip()]
        return values or ["http://localhost:5173"]

    @property
    def max_request_bytes(self) -> int:
        try:
            return max(16_384, min(10_000_000, int(get("MAX_REQUEST_BYTES", "2000000"))))
        except ValueError:
            return 2_000_000

    @property
    def api_version(self) -> str:
        return "2.0.0"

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
            "gemini_max_retries": self.gemini_max_retries if self.gemini_api_key else None,
            "places_categories": self.places_categories if self.google_places_key else [],
            "backend": {"name": "Wanderly AI Travel Companion 2.0 API", "version": self.api_version, "database": "sqlite"},
            "features": {
                "structured_ai_validation": True,
                "places_cache": bool(self.google_places_key),
                "ml_recommendations": True,
                "ml_model": "content-tfidf-v1",
                "maps": True,
                "map_provider": "OpenStreetMap tiles via Leaflet",
                "route_estimates": "nearest-neighbour heuristic over Haversine distances",
                "authentication": self.auth_enabled,
                "auth_token_ttl_hours": self.auth_token_ttl_hours if self.auth_enabled else None,
            },
        }


settings = Settings()
