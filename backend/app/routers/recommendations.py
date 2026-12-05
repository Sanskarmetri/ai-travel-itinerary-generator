"""Standalone recommendation endpoint."""
from __future__ import annotations

from fastapi import APIRouter

from .. import weather as weather_api
from ..ml.recommender import recommend
from ..schemas.recommendation import RecommendationRequest

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.post("/recommendations")
def recommendations(body: RecommendationRequest):
    """Standalone explainable recommendations.

    This endpoint is independent of itinerary generation and can be tested
    directly. It uses the same deterministic ranker embedded in generated trips.
    """
    payload = body.model_dump()
    weather_data = None
    if body.include_weather:
        weather_data = weather_api.get_weather(body.destination, body.duration_days, None)
    return recommend(payload, weather_data, limit=body.limit)
