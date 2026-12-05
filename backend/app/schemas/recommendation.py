"""Request schema for the standalone recommendation endpoint."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator


class RecommendationRequest(BaseModel):
    destination: str = Field(min_length=2, max_length=120)
    interests: list[str] = Field(default_factory=list, max_length=15)
    budget_inr: float = Field(default=0, ge=0, le=10_000_000)
    duration_days: int = Field(default=3, ge=1, le=30)
    travel_type: str = Field(default="Friends", max_length=40)
    accommodation: str = Field(default="Mid-range", max_length=40)
    transportation: str = Field(default="Car", max_length=40)
    additional_requirements: str = Field(default="", max_length=600)
    limit: int = Field(default=6, ge=1, le=20)
    include_weather: bool = True

    @field_validator("interests")
    @classmethod
    def clean_interests(cls, value: list[str]) -> list[str]:
        cleaned = []
        for interest in value:
            text = str(interest).strip()
            if text and text not in cleaned:
                cleaned.append(text[:60])
        return cleaned[:15]

    @field_validator("additional_requirements")
    @classmethod
    def trim_notes(cls, value: str) -> str:
        return (value or "").strip()[:600]
