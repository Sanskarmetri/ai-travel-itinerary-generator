"""FastAPI application: REST API composition, middleware and error envelopes.

Domain endpoints live in :mod:`app.routers` so authentication, itineraries,
recommendations and n8n callbacks can evolve and be tested independently.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from . import database
from .config import settings
from .routers import auth_routes, itineraries, n8n, recommendations


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.init_db()
    yield


app = FastAPI(
    title="AI Travel Companion 2.0 API",
    version=settings.api_version,
    description="Validated trip planning, recommendations, weather, places, budget, PDF and n8n orchestration.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Internal-Token", "Authorization"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Add low-risk hardening headers without changing API behaviour."""
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > settings.max_request_bytes:
        return JSONResponse(
            status_code=413,
            content={"detail": "Request body is too large"},
        )
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), camera=(), microphone=()")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        loc = ".".join(
            str(part)
            for part in error.get("loc", [])
            if part not in ("body", "query", "path")
        )
        errors.append(
            f"{loc}: {error.get('msg', 'invalid value')}" if loc else error.get("msg", "invalid value")
        )
    return JSONResponse(status_code=422, content={"detail": "Invalid trip data", "errors": errors})


@app.exception_handler(ValidationError)
async def pydantic_handler(_: Request, exc: ValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid data", "errors": [e["msg"] for e in exc.errors()]},
    )


@app.get("/api/health")
def health():
    # Do not disclose the absolute filesystem path or credentials.
    return {
        "status": "ok",
        "version": settings.api_version,
        "database": "sqlite",
        "mode": settings.active_mode,
    }


@app.get("/api/config")
def public_config():
    return settings.public_config()


app.include_router(auth_routes.router)
app.include_router(recommendations.router)
app.include_router(itineraries.router)
app.include_router(n8n.router)
