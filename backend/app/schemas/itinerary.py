"""Pydantic validation for every itinerary that reaches the application.

The local engine, direct Gemini client, and n8n callback all pass through this
schema. It is intentionally tolerant about *extra* descriptive fields (for
example recommendation explanations) while strict about the fields the UI and
database depend on.
"""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ItineraryActivity(BaseModel):
    model_config = ConfigDict(extra="allow")

    time: str = Field(default="Flexible", max_length=40)
    place: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2_000)
    estimated_cost: int = Field(default=0, ge=0)
    travel_duration: str = Field(default="Confirm locally", max_length=200)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    place_id: Optional[str] = Field(default=None, max_length=300)
    rating: Optional[float] = Field(default=None, ge=0, le=5)
    opening_hours: Optional[list[str]] = None
    source: Optional[str] = Field(default=None, max_length=100)

    @field_validator("estimated_cost", mode="before")
    @classmethod
    def coerce_cost(cls, value: Any) -> int:
        try:
            return max(0, int(float(value or 0)))
        except (TypeError, ValueError):
            return 0


class ItineraryDay(BaseModel):
    model_config = ConfigDict(extra="allow")

    day: int = Field(ge=1, le=30)
    title: str = Field(default="", max_length=300)
    activities: list[ItineraryActivity] = Field(default_factory=list, max_length=12)
    alternative: Optional[str] = Field(default=None, max_length=1_000)
    estimated_day_cost: Optional[int] = Field(default=None, ge=0)


class BudgetBreakdown(BaseModel):
    model_config = ConfigDict(extra="allow")

    transport: int = Field(default=0, ge=0)
    accommodation: int = Field(default=0, ge=0)
    food: int = Field(default=0, ge=0)
    activities: int = Field(default=0, ge=0)
    miscellaneous: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)

    @field_validator("*", mode="before")
    @classmethod
    def coerce_money(cls, value: Any) -> int:
        try:
            return max(0, int(round(float(value or 0))))
        except (TypeError, ValueError):
            return 0


class ItineraryPlan(BaseModel):
    model_config = ConfigDict(extra="allow")

    destination: str = Field(min_length=1, max_length=200)
    starting_location: str = Field(default="", max_length=200)
    duration: int = Field(ge=1, le=30)
    overview: str = Field(default="", max_length=4_000)
    daily_itinerary: list[ItineraryDay] = Field(min_length=1, max_length=30)
    budget_breakdown: BudgetBreakdown = Field(default_factory=BudgetBreakdown)
    travel_tips: list[str] = Field(default_factory=list, max_length=40)
    packing_suggestions: list[str] = Field(default_factory=list, max_length=40)
    alternative_activities: list[str] = Field(default_factory=list, max_length=40)
    food_recommendations: list[str] = Field(default_factory=list, max_length=40)
    accommodation_suggestions: list[str] = Field(default_factory=list, max_length=40)
    places_to_visit: list[str] = Field(default_factory=list, max_length=80)
    recommendations: list[dict] = Field(default_factory=list, max_length=40)
    route: Optional[dict] = None
    cost_disclaimer: str = Field(default="", max_length=2_000)
    estimation_method: Optional[str] = Field(default=None, max_length=100)
    ai_usage: Optional[dict] = None
    budget_verdict: Optional[dict] = None
    optimizations: list[dict] = Field(default_factory=list)
    original_estimated_total: Optional[int] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def check_day_count(self):
        # A malformed AI response may contain duplicate or missing day numbers.
        # Normalise them deterministically instead of discarding the plan.
        for index, day in enumerate(self.daily_itinerary, start=1):
            if day.day != index:
                day.day = index
        return self


def validate_itinerary_plan(data: dict) -> dict:
    """Validate and return a JSON-safe, normalised itinerary dictionary.

    Raises:
        ValueError: when the payload cannot be trusted as an itinerary.
    """
    plan = ItineraryPlan.model_validate(data)
    return plan.model_dump(mode="json")
