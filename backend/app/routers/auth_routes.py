"""Optional account registration, login and profile endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from .. import auth, database
from ..config import settings
from ..deps import require_user
from ..models import LoginRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _auth_response(user: dict) -> dict:
    return {"token": auth.create_access_token(user["id"]), "user": auth.public_user(user)}


@router.post("/register")
def register(body: RegisterRequest):
    if not settings.auth_enabled:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured. Set AUTH_SECRET to enable accounts.",
        )
    if database.get_user_by_email(body.email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    try:
        user = database.create_user(body.email, body.name, auth.hash_password(body.password))
    except Exception as exc:
        # The UNIQUE constraint is the final race-condition guard.
        if "UNIQUE" in str(exc).upper():
            raise HTTPException(status_code=409, detail="An account with this email already exists") from exc
        raise
    return _auth_response(user)


@router.post("/login")
def login(body: LoginRequest):
    if not settings.auth_enabled:
        raise HTTPException(
            status_code=503,
            detail="Authentication is not configured. Set AUTH_SECRET to enable accounts.",
        )
    user = database.get_user_by_email(body.email)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return _auth_response(user)


@router.get("/me")
def me(user: dict = Depends(require_user)):
    return auth.public_user(user)
