"""Offline evaluation for the content-based recommender.

Run from the backend directory:

    .venv/bin/python -m app.ml.evaluate

The test set is synthetic and derived from the dataset's own editorial labels.
It is a retrieval sanity check, **not** evidence of real-world user satisfaction
or predictive accuracy. The output states that limitation explicitly.
"""
from __future__ import annotations

import json
import math
from collections import Counter
from typing import Iterable

from .recommender import load_dataset, recommend


def _dcg(relevances: Iterable[int]) -> float:
    return sum(
        (2 ** relevance - 1) / math.log2(index + 2)
        for index, relevance in enumerate(relevances)
    )


def evaluate(limit: int = 5) -> dict:
    dataset = load_dataset()
    attractions = dataset["attractions"]
    destinations = sorted({record["destination"] for record in attractions})
    interests = sorted({
        interest
        for record in attractions
        for interest in (record.get("interests") or [])
    })

    rows = []
    seen_recommended = set()
    precisions = []
    recalls = []
    ndcgs = []

    for destination in destinations:
        for interest in interests:
            relevant = {
                record["id"]
                for record in attractions
                if record["destination"] == destination
                and interest in (record.get("interests") or [])
            }
            if not relevant:
                continue
            request = {
                "destination": destination,
                "interests": [interest],
                "budget_inr": 15_000,
                "duration_days": 3,
                "travel_type": "Friends",
                "accommodation": "Mid-range",
                "transportation": "Car",
            }
            result = recommend(request, weather=None, limit=limit)
            recommended = [item["id"] for item in result["recommendations"]]
            seen_recommended.update(recommended)
            hits = len(set(recommended) & relevant)
            precision = hits / max(1, len(recommended))
            recall = hits / max(1, len(relevant))
            relevance_vector = [1 if item_id in relevant else 0 for item_id in recommended]
            ideal = [1] * min(len(relevant), limit)
            ndcg = _dcg(relevance_vector) / max(_dcg(ideal), 1e-9)
            precisions.append(precision)
            recalls.append(recall)
            ndcgs.append(ndcg)
            rows.append(
                {
                    "destination": destination,
                    "query_interest": interest,
                    "recommended_ids": recommended,
                    "relevant_ids": sorted(relevant),
                    "precision_at_k": round(precision, 4),
                    "recall_at_k": round(recall, 4),
                    "ndcg_at_k": round(ndcg, 4),
                }
            )

    category_counts = Counter(record.get("category") for record in attractions)
    destination_counts = Counter(record.get("destination") for record in attractions)
    return {
        "model": "content-tfidf-v1",
        "dataset_version": dataset["version"],
        "dataset_size": len(attractions),
        "destinations": destinations,
        "interest_label_count": len(interests),
        "category_counts": dict(sorted(category_counts.items())),
        "destination_counts": dict(sorted(destination_counts.items())),
        "scenarios": len(rows),
        "mean_precision_at_k": round(sum(precisions) / max(1, len(precisions)), 4),
        "mean_recall_at_k": round(sum(recalls) / max(1, len(recalls)), 4),
        "mean_ndcg_at_k": round(sum(ndcgs) / max(1, len(ndcgs)), 4),
        "catalogue_coverage_at_k": round(len(seen_recommended) / max(1, len(attractions)), 4),
        "limitation": (
            "This is a synthetic retrieval sanity check using the dataset's editorial "
            "interest labels. It is not a measure of real-world satisfaction, and the "
            "engine has not been trained on user behaviour."
        ),
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
