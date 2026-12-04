"""Reusable Google Places API (New) service.

Design rules:

* The API key stays in the ``X-Goog-Api-Key`` header.
* Results are cached in-process to reduce billable calls.
* The caller receives ``(places, quality)`` and can always fall back honestly.
* No rating, review count, address, coordinate, or opening hour is invented.
* Only fields explicitly requested in the field mask are read.
"""
from __future__ import annotations

import threading
import time
from typing import Iterable

import httpx

from .config import settings

SEARCH_TEXT_URL = "https://places.googleapis.com/v1/places:searchText"
SEARCH_NEARBY_URL = "https://places.googleapis.com/v1/places:searchNearby"
DETAILS_URL = "https://places.googleapis.com/v1/places/{place_id}"

FIELD_MASK = ",".join(
    [
        "places.id",
        "places.displayName",
        "places.rating",
        "places.userRatingCount",
        "places.formattedAddress",
        "places.location",
        "places.types",
        "places.priceLevel",
        "places.regularOpeningHours.weekdayDescriptions",
        "places.photos.name",
        "places.photos.widthPx",
        "places.photos.heightPx",
        "places.websiteUri",
        "places.googleMapsUri",
        "places.businessStatus",
    ]
)

CATEGORY_QUERIES = {
    "attractions": "tourist attractions in {destination}",
    "restaurants": "local restaurants in {destination}",
    "hotels": "hotels and homestays in {destination}",
}

_CACHE: dict[str, tuple[float, list[dict], dict]] = {}
_CACHE_LOCK = threading.Lock()
_RATE_LOCK = threading.Lock()
_RATE_TIMES: list[float] = []


def clear_cache() -> None:
    """Clear the in-process cache (used by tests and admin diagnostics)."""
    with _CACHE_LOCK:
        _CACHE.clear()
    with _RATE_LOCK:
        _RATE_TIMES.clear()


def _cached(key: str) -> tuple[list[dict], dict] | None:
    if settings.places_cache_ttl <= 0:
        return None
    with _CACHE_LOCK:
        item = _CACHE.get(key)
        if not item:
            return None
        expires_at, places, quality = item
        if expires_at < time.monotonic():
            _CACHE.pop(key, None)
            return None
        return places, {**quality, "cache": "hit"}


def _store(key: str, places: list[dict], quality: dict) -> None:
    if settings.places_cache_ttl <= 0:
        return
    with _CACHE_LOCK:
        _CACHE[key] = (time.monotonic() + settings.places_cache_ttl, places, quality)


def _rate_limit_ok() -> bool:
    now = time.monotonic()
    window = 60.0
    with _RATE_LOCK:
        _RATE_TIMES[:] = [t for t in _RATE_TIMES if now - t < window]
        if len(_RATE_TIMES) >= settings.places_rate_limit_per_minute:
            return False
        _RATE_TIMES.append(now)
        return True


def _headers() -> dict[str, str]:
    return {
        "X-Goog-Api-Key": settings.google_places_key,
        "X-Goog-FieldMask": FIELD_MASK,
        "Content-Type": "application/json",
        "User-Agent": "wanderly-ai-travel-companion/2.0",
    }


def _normalise_place(place: dict, category: str) -> dict:
    location = place.get("location") or {}
    photo_refs = []
    for photo in place.get("photos") or []:
        name = photo.get("name")
        if name:
            photo_refs.append(
                {
                    "name": name,
                    "width": photo.get("widthPx"),
                    "height": photo.get("heightPx"),
                }
            )
    hours = (place.get("regularOpeningHours") or {}).get("weekdayDescriptions")
    return {
        "place_id": place.get("id"),
        "name": (place.get("displayName") or {}).get("text"),
        "rating": place.get("rating"),
        "reviews": place.get("userRatingCount"),
        "address": place.get("formattedAddress"),
        "latitude": location.get("latitude"),
        "longitude": location.get("longitude"),
        "types": place.get("types") or [],
        "price_level": place.get("priceLevel"),
        "opening_hours": hours if isinstance(hours, list) else None,
        "photos": photo_refs,
        "website": place.get("websiteUri"),
        "maps_url": place.get("googleMapsUri"),
        "business_status": place.get("businessStatus"),
        "category": category,
        "source": "Google Places API (live)",
    }


def _search_one(destination: str, category: str, max_results: int) -> tuple[list[dict], str | None]:
    query = CATEGORY_QUERIES.get(category, f"{category} in {{destination}}").format(destination=destination)
    if not _rate_limit_ok():
        return [], "Google Places per-minute rate limit reached; no additional requests were sent."
    with httpx.Client(timeout=settings.places_timeout, follow_redirects=True) as client:
        response = client.post(
            SEARCH_TEXT_URL,
            headers=_headers(),
            json={
                "textQuery": query,
                "maxResultCount": max(1, min(20, int(max_results))),
                "languageCode": "en",
                "regionCode": "IN",
            },
        )
    if response.status_code != 200:
        return [], f"Google Places returned HTTP {response.status_code}."
    rows = response.json().get("places") or []
    return [_normalise_place(p, category) for p in rows if p.get("displayName")], None


def get_places(
    destination: str,
    categories: Iterable[str] | None = None,
    max_results: int = 8,
) -> tuple[list[dict], dict]:
    """Return live Places results plus a transparent data-quality object.

    The default is the original attractions-only behaviour. Operators can opt
    into restaurants and hotels with ``PLACES_CATEGORIES``.
    """
    if not settings.google_places_key:
        return [], {
            "available": False,
            "source": "Google Places (not configured)",
            "note": "No GOOGLE_PLACES_API_KEY set; place data was not retrieved.",
            "categories": [],
            "cache": "disabled",
        }

    selected = [c for c in (categories or settings.places_categories) if c in CATEGORY_QUERIES]
    selected = selected or ["attractions"]
    places: list[dict] = []
    errors: list[str] = []
    cache_hits = 0
    for category in selected:
        key = f"{destination.strip().lower()}|{category}|{max_results}"
        cached = _cached(key)
        if cached is not None:
            rows, _ = cached
            places.extend(rows)
            cache_hits += 1
            continue
        try:
            rows, error = _search_one(destination, category, max_results)
        except Exception as exc:  # network failure must not break generation
            rows, error = [], f"Google Places failed ({type(exc).__name__})."
        if error:
            errors.append(f"{category}: {error}")
        if rows:
            places.extend(rows)
            _store(key, rows, {"available": True, "source": "Google Places API (live)"})

    # Deduplicate by place_id while preserving order.
    seen = set()
    unique = []
    for place in places:
        marker = place.get("place_id") or (place.get("name"), place.get("address"))
        if marker in seen:
            continue
        seen.add(marker)
        unique.append(place)

    if not unique:
        return [], {
            "available": False,
            "source": "Google Places (error)",
            "note": "; ".join(errors) or "No Places results were returned.",
            "categories": selected,
            "cache": "miss" if cache_hits == 0 else "partial",
        }
    return unique, {
        "available": True,
        "source": "Google Places API (live)",
        "note": "; ".join(errors),
        "categories": selected,
        "cache": "hit" if cache_hits == len(selected) else ("partial" if cache_hits else "miss"),
        "count": len(unique),
    }


def place_details(place_id: str) -> tuple[dict | None, dict]:
    """Fetch details for one place using the same explicit field mask."""
    if not settings.google_places_key:
        return None, {
            "available": False,
            "source": "Google Places (not configured)",
            "note": "No GOOGLE_PLACES_API_KEY set; place details were not retrieved.",
        }
    if not place_id or len(place_id) > 300:
        return None, {"available": False, "source": "Google Places", "note": "Invalid place id."}
    if not _rate_limit_ok():
        return None, {"available": False, "source": "Google Places", "note": "Rate limit reached."}
    try:
        with httpx.Client(timeout=settings.places_timeout, follow_redirects=True) as client:
            response = client.get(
                DETAILS_URL.format(place_id=place_id),
                headers=_headers(),
                params={"languageCode": "en", "regionCode": "IN"},
            )
        if response.status_code != 200:
            return None, {
                "available": False,
                "source": "Google Places (error)",
                "note": f"Place details returned HTTP {response.status_code}.",
            }
        return _normalise_place(response.json(), "details"), {
            "available": True,
            "source": "Google Places API (live)",
            "note": "",
        }
    except Exception as exc:
        return None, {
            "available": False,
            "source": "Google Places (error)",
            "note": f"Place details failed ({type(exc).__name__}).",
        }


def search_nearby(
    latitude: float,
    longitude: float,
    category: str = "attractions",
    radius_m: int = 5_000,
    max_results: int = 10,
) -> tuple[list[dict], dict]:
    """Nearby search. ``category`` must be one of attractions/restaurants/hotels."""
    if not settings.google_places_key:
        return [], {
            "available": False,
            "source": "Google Places (not configured)",
            "note": "No GOOGLE_PLACES_API_KEY set; nearby search was not performed.",
        }
    if category not in CATEGORY_QUERIES:
        return [], {"available": False, "source": "Google Places", "note": "Unsupported category."}
    included = {
        "attractions": ["tourist_attraction", "point_of_interest"],
        "restaurants": ["restaurant", "cafe"],
        "hotels": ["lodging", "hotel"],
    }[category]
    if not _rate_limit_ok():
        return [], {"available": False, "source": "Google Places", "note": "Rate limit reached."}
    try:
        with httpx.Client(timeout=settings.places_timeout, follow_redirects=True) as client:
            response = client.post(
                SEARCH_NEARBY_URL,
                headers=_headers(),
                json={
                    "includedTypes": included,
                    "maxResultCount": max(1, min(20, int(max_results))),
                    "locationRestriction": {
                        "circle": {
                            "center": {"latitude": float(latitude), "longitude": float(longitude)},
                            "radius": max(100, min(50_000, int(radius_m))),
                        }
                    },
                    "languageCode": "en",
                    "regionCode": "IN",
                },
            )
        if response.status_code != 200:
            return [], {
                "available": False,
                "source": "Google Places (error)",
                "note": f"Nearby search returned HTTP {response.status_code}.",
            }
        rows = response.json().get("places") or []
        return [_normalise_place(p, category) for p in rows if p.get("displayName")], {
            "available": True,
            "source": "Google Places API (live)",
            "note": "",
            "count": len(rows),
        }
    except Exception as exc:
        return [], {
            "available": False,
            "source": "Google Places (error)",
            "note": f"Nearby search failed ({type(exc).__name__}).",
        }
