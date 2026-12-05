"""Genuine content-based recommendation engine.

This module does **not** pretend to be a trained collaborative-filtering model.
It implements a transparent TF-IDF + cosine-similarity ranker over a small,
documented attraction catalogue, then combines that similarity with explicit
budget, weather, audience, popularity, and proximity features.

Every component score is returned so the UI can explain *why* an attraction
was ranked. No rating, review count, live price, or opening hour is fabricated.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Iterable

DATA_PATH = Path(__file__).with_name("data") / "attractions.json"
MODEL_VERSION = "content-tfidf-v1"
MODEL_NAME = "Wanderly content-based attraction ranker"

WEIGHTS = {
    "interest_similarity": 0.30,
    "tag_overlap": 0.18,
    "budget_fit": 0.14,
    "weather_fit": 0.15,
    "audience_fit": 0.09,
    "editorial_popularity": 0.09,
    "proximity": 0.05,
}

DESTINATION_ALIASES = {
    "coorg": "coorg",
    "kodagu": "coorg",
    "mysuru": "mysuru",
    "mysore": "mysuru",
    "goa": "goa",
    "jaipur": "jaipur",
    "munnar": "munnar",
    "hampi": "hampi",
}

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "the", "to", "with", "near", "via",
    "your", "you", "we", "our", "this", "that", "these", "those", "into",
}


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z][a-z0-9]+", (text or "").lower())
    return [token for token in tokens if token not in STOPWORDS and len(token) > 2]


def _record_document(record: dict) -> str:
    parts = [
        record.get("name", ""),
        record.get("destination", ""),
        record.get("state", ""),
        record.get("category", ""),
        " ".join(record.get("tags") or []),
        " ".join(record.get("interests") or []),
        " ".join(record.get("audiences") or []),
        record.get("description", ""),
    ]
    return " ".join(parts)


def _idf(documents: Iterable[str]) -> dict[str, float]:
    docs = list(documents)
    n = max(1, len(docs))
    df: Counter[str] = Counter()
    for document in docs:
        df.update(set(_tokenize(document)))
    return {term: math.log((1 + n) / (1 + count)) + 1.0 for term, count in df.items()}


def _tfidf_vector(text: str, idf: dict[str, float]) -> dict[str, float]:
    tokens = _tokenize(text)
    if not tokens:
        return {}
    counts = Counter(tokens)
    length = float(len(tokens))
    vector = {term: (count / length) * idf.get(term, 1.0) for term, count in counts.items()}
    norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
    return {term: value / norm for term, value in vector.items()}


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    if len(left) > len(right):
        left, right = right, left
    return max(0.0, min(1.0, sum(value * right.get(term, 0.0) for term, value in left.items())))


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


@lru_cache(maxsize=1)
def load_dataset() -> dict:
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    records = payload.get("attractions") or []
    ids = [record.get("id") for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Attraction dataset contains duplicate ids")
    return {
        "version": payload.get("version", "unknown"),
        "updated": payload.get("updated"),
        "description": payload.get("description", ""),
        "attractions": records,
    }


def clear_model_cache() -> None:
    load_dataset.cache_clear()


def _normalise_destination(name: str) -> str | None:
    key = (name or "").strip().lower()
    if key in DESTINATION_ALIASES:
        return DESTINATION_ALIASES[key]
    for alias, canonical in DESTINATION_ALIASES.items():
        if alias in key:
            return canonical
    return None


def _destination_records(destination: str) -> list[dict]:
    key = _normalise_destination(destination)
    if not key:
        return []
    return [
        record for record in load_dataset()["attractions"]
        if _normalise_destination(record.get("destination", "")) == key
    ]


def destination_center(destination: str) -> tuple[float, float] | None:
    records = _destination_records(destination)
    if not records:
        return None
    lat = sum(float(r["latitude"]) for r in records) / len(records)
    lon = sum(float(r["longitude"]) for r in records) / len(records)
    return lat, lon


def _normalise_place_name(name: str) -> str:
    return " ".join(_tokenize(name or ""))


def find_attraction(destination: str, place_name: str) -> dict | None:
    """Find a curated record by name for map coordinates.

    Matching is conservative: exact normalised name, then containment, then
    high token overlap. It never invents coordinates for an unknown place.
    """
    wanted = _normalise_place_name(place_name)
    if not wanted:
        return None
    records = _destination_records(destination)
    for record in records:
        if _normalise_place_name(record.get("name", "")) == wanted:
            return record
    for record in records:
        candidate = _normalise_place_name(record.get("name", ""))
        if candidate and (candidate in wanted or wanted in candidate):
            return record
    wanted_tokens = set(wanted.split())
    best = None
    best_overlap = 0.0
    for record in records:
        candidate_tokens = set(_normalise_place_name(record.get("name", "")).split())
        if not candidate_tokens:
            continue
        overlap = len(wanted_tokens & candidate_tokens) / len(wanted_tokens | candidate_tokens)
        if overlap > best_overlap:
            best, best_overlap = record, overlap
    return best if best_overlap >= 0.5 else None


def _weather_context(weather: dict | None) -> dict:
    daily = (weather or {}).get("daily") or []
    rains = [
        float(day.get("rain_chance"))
        for day in daily
        if isinstance(day.get("rain_chance"), (int, float))
    ]
    highs = [
        float(day.get("max"))
        for day in daily
        if isinstance(day.get("max"), (int, float))
    ]
    if not rains:
        return {
            "available": False,
            "avg_rain": None,
            "avg_high": None,
            "note": "Live weather was not available; weather suitability is neutral.",
        }
    return {
        "available": True,
        "avg_rain": round(sum(rains) / len(rains), 1),
        "avg_high": round(sum(highs) / len(highs), 1) if highs else None,
        "note": "Live Open-Meteo forecast used for weather suitability.",
    }


def _weather_fit(record: dict, weather: dict) -> tuple[float, str]:
    if not weather.get("available"):
        return 0.55, weather.get("note", "Weather suitability is neutral.")
    rain = weather.get("avg_rain") or 0.0
    high = weather.get("avg_high")
    indoor = bool(record.get("indoor"))
    sensitivity = record.get("weather_sensitivity", "rain")

    if sensitivity == "none":
        return 0.8, "Weather sensitivity is low for this stop."
    if rain >= 60:
        score = 0.95 if indoor else 0.2
        text = (
            f"Indoor option during a wet forecast (average rain chance {rain:.0f}%)."
            if indoor else
            f"Outdoor stop with a high forecast rain chance ({rain:.0f}%); keep a backup."
        )
    elif rain >= 35:
        score = 0.9 if indoor else 0.55
        text = (
            f"Indoor option with a moderate rain chance ({rain:.0f}%)."
            if indoor else
            f"Outdoor stop with a moderate rain chance ({rain:.0f}%); carry rain protection."
        )
    else:
        score = 0.75 if indoor else 0.95
        text = (
            f"Indoor stop available; rain chance is low ({rain:.0f}%)."
            if indoor else
            f"Outdoor conditions look suitable (average rain chance {rain:.0f}%)."
        )

    if high is not None and high >= 35:
        if indoor:
            score = min(1.0, score + 0.08)
            text += f" The forecast high is {high:.0f}°C, so an indoor break helps."
        elif not indoor:
            score = max(0.0, score - 0.3)
            text += f" The forecast high is {high:.0f}°C; schedule this early or late."
    return round(max(0.0, min(1.0, score)), 4), text


def _tag_overlap(record: dict, interests: list[str]) -> tuple[float, int]:
    wanted = {interest.strip().lower() for interest in interests if interest.strip()}
    if not wanted:
        return 0.5, 0
    labels = {
        str(label).strip().lower()
        for label in (record.get("interests") or []) + (record.get("tags") or [])
    }
    matched = wanted & labels
    return round(len(matched) / max(1, len(wanted)), 4), len(matched)


def _audience_fit(record: dict, travel_type: str | None) -> tuple[float, str]:
    if not travel_type:
        return 0.7, "No travel type supplied; audience fit is neutral."
    audiences = {str(value).lower() for value in (record.get("audiences") or [])}
    if travel_type.strip().lower() in audiences:
        return 1.0, f"Curated as suitable for {travel_type.lower()} travellers."
    return 0.45, f"Not specifically tagged for {travel_type.lower()} travellers."


def _budget_fit(record: dict, budget_inr: float, days: int) -> tuple[float, str]:
    if budget_inr <= 0:
        return 0.4, "No activity budget supplied; cost fit is neutral."
    per_activity = budget_inr / max(1, days) / 4.0
    cost = float(record.get("estimated_cost_inr") or 0)
    if cost <= per_activity:
        return 1.0, (
            f"Estimated entry cost ₹{cost:,.0f} fits the calculated activity budget "
            f"of about ₹{per_activity:,.0f}."
        )
    score = max(0.0, 1.0 - ((cost - per_activity) / max(per_activity, 1.0)))
    return round(score, 4), (
        f"Estimated entry cost ₹{cost:,.0f} is above the calculated activity budget "
        f"of about ₹{per_activity:,.0f}; treat it as an optional splurge."
    )


def recommend(
    request: dict,
    weather: dict | None = None,
    limit: int = 6,
) -> dict:
    """Rank attractions for a trip request.

    Returns the model metadata, transparent component scores, human-readable
    reasons, and the ranked records. The ranker is deterministic.
    """
    destination_input = str(request.get("destination") or "")
    records = _destination_records(destination_input)
    dataset = load_dataset()
    if not records:
        return {
            "model": {
                "name": MODEL_NAME,
                "version": MODEL_VERSION,
                "type": "content-based ranking; not trained on user behaviour",
                "weights": WEIGHTS,
                "dataset_version": dataset["version"],
                "dataset_size": len(dataset["attractions"]),
            },
            "destination": destination_input,
            "recommendations": [],
            "note": (
                "No curated attractions exist for this destination. The engine "
                "does not invent recommendations for places outside its documented dataset."
            ),
            "weather": _weather_context(weather),
        }

    interests = [str(value) for value in (request.get("interests") or []) if str(value).strip()]
    travel_type = request.get("travel_type")
    budget = float(request.get("budget_inr") or 0)
    days = max(1, int(request.get("duration_days") or 1))

    all_documents = [_record_document(record) for record in dataset["attractions"]]
    idf = _idf(all_documents)
    profile_text = " ".join(
        interests * 3
        + [
            str(travel_type or ""),
            str(request.get("accommodation") or ""),
            str(request.get("transportation") or ""),
            str(request.get("additional_requirements") or ""),
            "travel",
        ]
    )
    profile_vector = _tfidf_vector(profile_text, idf)
    weather_ctx = _weather_context(weather)
    center = destination_center(destination_input)

    ranked = []
    for record in records:
        interest_similarity = _cosine(profile_vector, _tfidf_vector(_record_document(record), idf))
        tag_overlap, matched_tags = _tag_overlap(record, interests)
        budget_fit, budget_reason = _budget_fit(record, budget, days)
        weather_fit, weather_reason = _weather_fit(record, weather_ctx)
        audience_fit, audience_reason = _audience_fit(record, travel_type)
        popularity = float(record.get("editorial_popularity") or 0.0)
        if center:
            distance_km = _haversine_km(
                center[0], center[1],
                float(record["latitude"]), float(record["longitude"]),
            )
            proximity = round(1.0 / (1.0 + distance_km / 25.0), 4)
            proximity_reason = f"About {distance_km:.1f} km from the destination centre."
        else:
            distance_km = None
            proximity = 0.5
            proximity_reason = "Destination centre is not available for proximity scoring."

        raw = {
            "interest_similarity": interest_similarity,
            "tag_overlap": tag_overlap,
            "budget_fit": budget_fit,
            "weather_fit": weather_fit,
            "audience_fit": audience_fit,
            "editorial_popularity": popularity,
            "proximity": proximity,
        }
        components = {
            name: {
                "raw": round(value, 4),
                "weight": WEIGHTS[name],
                "contribution": round(value * WEIGHTS[name], 4),
            }
            for name, value in raw.items()
        }
        score = round(100.0 * sum(item["contribution"] for item in components.values()), 1)

        reasons = []
        if interest_similarity >= 0.2:
            reasons.append(
                f"Content match: {interest_similarity * 100:.0f}% TF-IDF similarity to your interests and trip context."
            )
        if matched_tags:
            reasons.append(
                f"Shares {matched_tags} of your preference labels "
                f"({', '.join(sorted({str(i) for i in interests if str(i).strip()}))})."
            )
        reasons.append(budget_reason)
        reasons.append(weather_reason)
        reasons.append(audience_reason)
        reasons.append(
            f"Editorial popularity prior {popularity:.2f}/1.00 "
            "(curated, not a live user rating)."
        )
        reasons.append(proximity_reason)

        ranked.append(
            {
                **record,
                "score": score,
                "components": components,
                "reasons": reasons,
                "distance_from_center_km": round(distance_km, 2) if distance_km is not None else None,
                "score_explanation": (
                    "Score = weighted sum of TF-IDF interest similarity, preference-label overlap, "
                    "budget fit, weather fit, audience fit, editorial popularity, and proximity."
                ),
            }
        )

    ranked.sort(key=lambda item: (-item["score"], item["name"]))
    result_limit = max(1, min(20, int(limit or 6)))
    return {
        "model": {
            "name": MODEL_NAME,
            "version": MODEL_VERSION,
            "type": "content-based ranking; not trained on user behaviour",
            "weights": WEIGHTS,
            "dataset_version": dataset["version"],
            "dataset_size": len(dataset["attractions"]),
            "destination_candidates": len(records),
        },
        "destination": destination_input,
        "recommendations": ranked[:result_limit],
        "weather": weather_ctx,
        "disclaimer": (
            "Scores are calculated from the documented editorial dataset and your stated "
            "preferences. They are not live ratings, reviews, availability, or prices. "
            "Verify opening hours, access, and costs locally."
        ),
    }
