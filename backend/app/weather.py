"""Open-Meteo weather integration. No API key required; failures are explicit."""
from __future__ import annotations

from datetime import date, timedelta

import httpx

from .config import get

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Some destinations are regions/colloquial names; map them to a representative city.
WEATHER_ALIASES = {
    "coorg": "Madikeri",
    "kodagu": "Madikeri",
    "goa": "Panjim",
    "mysuru": "Mysuru",
    "mysore": "Mysuru",
    "munnar": "Munnar",
    "hampi": "Hospet",
    "jaipur": "Jaipur",
}

WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle", 53: "Drizzle",
    55: "Heavy drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 80: "Light showers",
    81: "Showers", 82: "Heavy showers", 95: "Thunderstorm",
}


def unavailable(note: str) -> dict:
    return {"available": False, "note": note, "location": None, "daily": [], "source": "Open-Meteo (unavailable)"}


def get_weather(destination: str, days: int = 3, start_date: str | None = None) -> dict:
    try:
        with httpx.Client(timeout=float(get("WEATHER_TIMEOUT_SECONDS", "8")), follow_redirects=True) as client:
            query_name = WEATHER_ALIASES.get(destination.strip().lower(), destination)
            geo = client.get(GEOCODE_URL, params={"name": query_name, "count": 5, "language": "en", "format": "json", "countryCode": "IN"})
            geo.raise_for_status()
            results = [r for r in (geo.json().get("results") or []) if r.get("country_code") == "IN"]
            if not results:
                geo = client.get(GEOCODE_URL, params={"name": query_name, "count": 1, "language": "en", "format": "json"})
                results = geo.json().get("results") or []
            if not results:
                return unavailable(f"No coordinates found for '{destination}' in Open-Meteo geocoding.")
            place = results[0]
            params = {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,weather_code",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": max(1, min(int(days), 14)),
            }
            if start_date:
                start = date.fromisoformat(start_date[:10])
                # Open-Meteo forecast horizon is ~16 days; only use trip dates when reachable.
                if date.today() <= start <= date.today() + timedelta(days=15):
                    params.pop("forecast_days")
                    params["start_date"] = start.isoformat()
                    params["end_date"] = (start + timedelta(days=max(0, int(days) - 1))).isoformat()
            date_note = ""
            forecast = client.get(FORECAST_URL, params=params)
            if forecast.status_code != 200 and "start_date" in params:
                # Requested dates beyond the forecast horizon: fall back to the current outlook.
                params.pop("start_date")
                params.pop("end_date")
                params["forecast_days"] = max(1, min(int(days), 14))
                date_note = "Requested travel dates are beyond the 16-day forecast horizon; showing the current outlook instead. "
                forecast = client.get(FORECAST_URL, params=params)
            forecast.raise_for_status()
            data = forecast.json()
            current = data.get("current", {})
            daily = data.get("daily", {})
            rows = []
            for i, day in enumerate(daily.get("time", [])):
                code = (daily.get("weather_code") or [None] * 20)[i] if i < len(daily.get("weather_code", [])) else None
                rows.append({
                    "date": day,
                    "min": (daily.get("temperature_2m_min") or [None] * 20)[i],
                    "max": (daily.get("temperature_2m_max") or [None] * 20)[i],
                    "rain_chance": (daily.get("precipitation_probability_max") or [0] * 20)[i] or 0,
                    "condition": WEATHER_CODES.get(code, "Unknown"),
                })
            return {
                "available": True,
                "source": "Open-Meteo API (live forecast)",
                "location": place.get("name", destination),
                "latitude": place.get("latitude"),
                "longitude": place.get("longitude"),
                "temperature_2m": current.get("temperature_2m"),
                "humidity": current.get("relative_humidity_2m"),
                "summary": WEATHER_CODES.get(current.get("weather_code"), "Current conditions"),
                "note": date_note,
                "daily": rows,
            }
    except Exception as exc:  # network failures must not break plan generation
        return unavailable(f"Weather API could not be reached ({type(exc).__name__}). No weather conditions were assumed.")
