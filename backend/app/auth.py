"""Small, dependency-free authentication primitives.

Passwords are stored as PBKDF2-HMAC-SHA256 hashes with a per-user random salt.
Access tokens are compact HMAC-signed payloads (not cookies), so the browser
must send them as ``Authorization: Bearer <token>``. No secret key is exposed
to the frontend through the config endpoint.

This is deliberate: the project keeps its SQLite deployment and avoids adding
an opaque auth dependency. If the operator has not configured ``AUTH_SECRET``,
registration and login are disabled rather than falling back to an insecure
default.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Optional

from .config import settings

PASSWORD_ITERATIONS = 260_000
PASSWORD_ALGORITHM = "pbkdf2_sha256"


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return f"{PASSWORD_ALGORITHM}${PASSWORD_ITERATIONS}${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt, expected = stored.split("$", 3)
        if algorithm != PASSWORD_ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            _b64decode(salt),
            int(iterations),
        )
        return hmac.compare_digest(_b64encode(digest), expected)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: str) -> str:
    secret = settings.auth_secret
    if not settings.auth_enabled:
        raise RuntimeError("AUTH_SECRET is not configured or is too short")
    now = int(time.time())
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + settings.auth_token_ttl_hours * 3600,
    }
    encoded = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64encode(signature)}"


def decode_access_token(token: str) -> Optional[dict]:
    secret = settings.auth_secret
    if not settings.auth_enabled or not token or "." not in token:
        return None
    encoded, provided_signature = token.rsplit(".", 1)
    expected = hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
    try:
        if not hmac.compare_digest(_b64encode(expected), provided_signature):
            return None
        payload = json.loads(_b64decode(encoded))
        if not isinstance(payload, dict) or not payload.get("sub"):
            return None
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def public_user(user: dict) -> dict:
    return {
        "id": user.get("id"),
        "email": user.get("email"),
        "name": user.get("name"),
        "created_at": user.get("created_at"),
    }
