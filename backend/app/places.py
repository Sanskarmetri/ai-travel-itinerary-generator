"""Optional Google Places enrichment. Disabled unless a key is configured."""
from __future__ import annotations

import httpx

from .config import settings

PLACES_URL = "https://places.googleapis.com/v1/places:searchText"


def get_places(destination: str) -> tuple[list, dict]:
    if not settings.google_places_key:
        return [], {"available": False, "source": "Google Places (not configured)", "note": "No GOOGLE_PLACES_API_KEY set; place data was not retrieved."}
    try:
        with httpx.Client(timeout=8, follow_redirects=True) as client:
            response = client.post(
                PLACES_URL,
                headers={
                    "X-Goog-Api-Key": settings.google_places_key,
                    "X-Goog-FieldMask": "places.displayName,places.rating,places.userRatingCount,places.formattedAddress",
                    "Content-Type": "application/json",
                },
                json={"textQuery": f"tourist attractions in {destination}", "maxResultCount": 8},
            )
            response.raise_for_status()
            places = [
                {
                    "name": p.get("displayName", {}).get("text"),
                    "rating": p.get("rating"),
                    "reviews": p.get("userRatingCount"),
                    "address": p.get("formattedAddress"),
                }
                for p in response.json().get("places", [])
            ]
            return places, {"available": True, "source": "Google Places API (live)", "note": ""}
    except Exception as exc:
        return [], {"available": False, "source": "Google Places (error)", "note": f"Places API failed ({type(exc).__name__}); no place data was used."}
