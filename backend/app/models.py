"""Pydantic request/response models with strict field validation."""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

TRAVEL_TYPES = ["Solo", "Friends", "Family", "Couple"]
TRANSPORT = ["Bike", "Car", "Bus", "Train", "Flight"]
INTERESTS = ["Nature", "Adventure", "Food", "Historical Places", "Shopping"]
ACCOMMODATIONS = ["Budget", "Mid-range", "Luxury"]


class TripRequest(BaseModel):
    starting_location: str = Field(min_length=2, max_length=100)
    destination: str = Field(min_length=2, max_length=100)
    travel_start_date: date
    duration_days: int = Field(ge=1, le=15)
    travellers: int = Field(ge=1, le=20)
    budget_inr: float = Field(gt=0, le=10_000_000)
    travel_type: Literal["Solo", "Friends", "Family", "Couple"]
    transportation: Literal["Bike", "Car", "Bus", "Train", "Flight"]
    interests: list[str] = Field(min_length=1, max_length=5)
    accommodation: Literal["Budget", "Mid-range", "Luxury"]
    additional_requirements: str = Field(default="", max_length=800)
    email: Optional[str] = Field(default=None, max_length=200)
    request_id: Optional[str] = Field(default=None, max_length=100)

    @field_validator("starting_location", "destination", "travel_type", "transportation", "accommodation", mode="before")
    @classmethod
    def tidy(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("interests", mode="before")
    @classmethod
    def validate_interests(cls, values):
        if isinstance(values, str):
            values = [v.strip() for v in values.split(",") if v.strip()]
        if not isinstance(values, list) or not values:
            raise ValueError("Select at least one interest")
        cleaned = []
        for item in values:
            if not isinstance(item, str) or item.strip() not in INTERESTS:
                raise ValueError(f"Unknown interest: {item}. Allowed: {', '.join(INTERESTS)}")
            if item.strip() not in cleaned:
                cleaned.append(item.strip())
        return cleaned

    @field_validator("email", mode="before")
    @classmethod
    def validate_email(cls, value):
        if value in (None, "", " "):
            return None
        value = str(value).strip()
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("Invalid email address")
        return value

    @model_validator(mode="after")
    def check_date(self):
        if self.travel_start_date < date.today():
            raise ValueError("travel_start_date cannot be in the past")
        return self


class ReplanRequest(BaseModel):
    additional_requirements: str = Field(default="", max_length=1_000)
    budget_inr: float | None = Field(default=None, gt=0, le=100_000_000)
    duration_days: int | None = Field(default=None, ge=1, le=15)
    interests: list[str] | None = Field(default=None, max_length=10)

    @field_validator("additional_requirements", mode="before")
    @classmethod
    def tidy_requirements(cls, value):
        return value.strip() if isinstance(value, str) else value


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=200)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name", "email", mode="before")
    @classmethod
    def tidy_identity(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("Invalid email address")
        return value.lower()


class LoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=200)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value):
        return value.strip().lower()


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class EmailRequest(BaseModel):
    email: str = Field(min_length=5, max_length=200)

    @field_validator("email")
    @classmethod
    def check(cls, value):
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("Invalid email address")
        return value


class N8nSaveRequest(BaseModel):
    request_id: Optional[str] = None
    itinerary: dict
    weather: Optional[dict] = None
    places: Optional[list] = None
    mode: str = "n8n"
    ai_source: str = "gemini"
    warnings: Optional[list[str]] = None
    data_quality: Optional[dict] = None


def as_dict(request: TripRequest) -> dict:
    data = request.model_dump(mode="json")
    data["travel_start_date"] = request.travel_start_date.isoformat()
    return data
