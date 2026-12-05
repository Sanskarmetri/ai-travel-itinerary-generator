"""Shared FastAPI dependencies and ownership helpers."""
from __future__ import annotations

import secrets
from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import auth, database
from .config import settings

bearer_scheme = HTTPBearer(auto_error=False)


def optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[dict]:
    """Resolve an optional Bearer token.

    Anonymous access remains available for the local single-user demo. A token
    that is present but invalid or expired is rejected instead of silently
    downgrading to anonymous access.
    """
    if credentials is None:
        return None
    payload = auth.decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")
    user = database.get_user(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


def require_user(user: Optional[dict] = Depends(optional_user)) -> dict:
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user


def accessible_trip(trip_id: str, user: Optional[dict]) -> dict:
    """Load a trip and enforce ownership for account-owned itineraries."""
    trip = database.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Itinerary not found")
    owner = trip.get("user_id")
    if owner and (not user or user.get("id") != owner):
        # Do not reveal whether another account owns this id.
        raise HTTPException(status_code=404, detail="Itinerary not found")
    return trip


def require_internal_token(token: Optional[str]) -> None:
    """Fail closed for n8n callbacks. No default shared secret is accepted."""
    expected = settings.internal_api_token
    if not expected or not token or not secrets.compare_digest(str(token), str(expected)):
        raise HTTPException(status_code=401, detail="Invalid or missing internal token")
