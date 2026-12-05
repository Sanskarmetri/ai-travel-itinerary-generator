# ML Recommendation Engine

**Model:** `content-tfidf-v1`  
**Dataset version:** `1.0.0`  
**Implementation:** `backend/app/ml/recommender.py`  
**Dataset:** `backend/app/ml/data/attractions.json`  
**Evaluation:** `backend/app/ml/evaluate.py`  
**Tests:** `tests/test_ml_recommender.py`

---

## 1. What this engine is — and is not

This is a **genuine, independently testable content-based ranking engine**. It:

- tokenises attraction records and user preference text;
- computes TF-IDF vectors and cosine similarity;
- combines similarity with explicit budget, weather, audience, editorial-popularity, and proximity features;
- returns a numeric score from 0–100;
- returns every component, its weight, and its contribution;
- returns human-readable reasons for each recommendation;
- is deterministic and runs locally without a paid API.

It is **not** a collaborative-filtering model trained on user behaviour. It has no user interaction logs, no click-through labels, and no live ratings. It must not be described as a trained recommendation model. The dataset's `editorial_popularity` field is a transparent editorial prior, not a user rating.

---

## 2. Dataset

The dataset contains **42 hand-curated attractions** across six destinations:

| Destination | Records |
| --- | ---: |
| Coorg | 7 |
| Mysuru | 7 |
| Goa | 7 |
| Jaipur | 7 |
| Munnar | 7 |
| Hampi | 7 |
| **Total** | **42** |

### Record schema

| Field | Meaning |
| --- | --- |
| `id` | Stable identifier |
| `name` | Attraction name |
| `destination`, `state` | Location |
| `category` | Coarse category such as `nature`, `heritage`, `beach`, `market` |
| `tags` | Short descriptive labels |
| `interests` | Editorial preference labels used by the ranker |
| `audiences` | Curated suitability labels: `Friends`, `Couple`, `Family`, `Solo` |
| `description` | Short neutral description |
| `estimated_cost_inr` | Clearly-labelled estimate, not a live price |
| `duration_hours` | Suggested visit duration estimate |
| `indoor` | Whether the stop is primarily indoor |
| `weather_sensitivity` | `rain`, `heat`, or `none` |
| `latitude`, `longitude` | Approximate coordinates for distance/proximity features |
| `editorial_popularity` | Editorial prior from 0–1; **not** a rating or review score |
| `best_season` | Editorial seasonal guidance |
| `source_note` | Verification caveat |

The catalogue deliberately does **not** contain hotel prices, ticket availability, live opening hours, ratings, review counts, or photographs represented as verified live data.

### Curation and data limitations

- Coordinates are approximate and must be verified before navigation.
- Costs are estimates and can change.
- Opening hours and access conditions are not stored as live facts.
- `editorial_popularity` is a heuristic prior created for ranking demonstrations. It is not derived from user reviews.
- The catalogue is intentionally small. Unsupported destinations return no recommendations rather than fabricated ones.

---

## 3. Features and weights

| Feature | Weight | Calculation |
| --- | ---: | --- |
| `interest_similarity` | 0.30 | Cosine similarity between the user TF-IDF vector and the attraction TF-IDF vector |
| `tag_overlap` | 0.18 | Fraction of the user's stated interest labels shared with the attraction's curated interests/tags |
| `budget_fit` | 0.14 | 1.0 when estimated entry cost is within the calculated per-activity budget; decays linearly above it |
| `weather_fit` | 0.15 | Indoor/outdoor suitability against average rain chance and forecast high from Open-Meteo |
| `audience_fit` | 0.09 | 1.0 when the trip type appears in the attraction's curated audiences; 0.45 otherwise |
| `editorial_popularity` | 0.09 | Curated 0–1 prior, explicitly not a rating |
| `proximity` | 0.05 | `1 / (1 + distance_from_destination_centre_km / 25)` using Haversine distance |

The weights sum to **1.0**. The final score is:

```text
score = 100 × Σ(weight_i × feature_i)
```

The per-activity budget is calculated as:

```text
per_activity_budget = total_budget / duration_days / 4
```

This is a documented heuristic, not a financial guarantee.

### Weather behaviour

- Rain chance ≥ 60%: outdoor stops are penalised; indoor stops are boosted.
- Rain chance 35–59%: outdoor stops receive a moderate score; indoor stops remain strong.
- Below 35%: outdoor stops receive a high score.
- Forecast high ≥ 35°C: outdoor stops are penalised and indoor stops are boosted.
- If live weather is unavailable, the weather feature returns a neutral 0.55 and states that no live weather was used.

### TF-IDF implementation

The implementation is dependency-free and deterministic:

1. Lowercase and tokenise on alphabetic tokens.
2. Remove common stopwords and short tokens.
3. Build a document-frequency index over all 42 records.
4. Compute IDF as `log((1 + N) / (1 + df)) + 1`.
5. Build normalised TF-IDF vectors.
6. Compute cosine similarity.

The user profile document combines stated interests (weighted by repetition), travel type, accommodation, transportation, additional requirements, and a generic `travel` token.

---

## 4. API

### `POST /api/recommendations`

Request:

```json
{
  "destination": "Coorg",
  "interests": ["Nature", "Photography"],
  "budget_inr": 12000,
  "duration_days": 3,
  "travel_type": "Friends",
  "accommodation": "Mid-range",
  "transportation": "Car",
  "additional_requirements": "Avoid long treks",
  "limit": 6,
  "include_weather": true
}
```

Response contains:

- `model` — name, version, type, weights, dataset metadata, candidate count;
- `recommendations` — ranked records with `score`, `components`, `reasons`, `distance_from_center_km`, and `score_explanation`;
- `weather` — the weather context used by the feature;
- `disclaimer` — explicit limitations.

Generated itineraries also include `recommendations`, `recommendation_model`, and `recommendation_note`. The results dashboard renders the top recommendations with a score bar, reasons, cost estimate, map link, and model version.

---

## 5. Offline evaluation

Run:

```bash
cd backend
.venv/bin/python -m app.ml.evaluate
```

The evaluation constructs synthetic queries from the dataset's editorial interest labels. For each destination × interest combination, it creates a profile, asks the ranker for the top 5, and compares the results with the attractions labelled with that interest.

### Current output (dataset 1.0.0)

| Metric | Value |
| --- | ---: |
| Scenarios | 46 |
| Mean precision@5 | 0.5565 |
| Mean recall@5 | 0.9757 |
| Mean NDCG@5 | 1.0000 |
| Catalogue coverage@5 across scenarios | 1.0000 |

**Interpretation:** these numbers are a retrieval sanity check on the dataset's own labels. They are not measures of real-world user satisfaction, and the model has not been trained on user behaviour. NDCG is 1.0 because the synthetic relevance set is generated from the same editorial labels used by the content model; this is expected and must not be presented as evidence of product quality.

---

## 6. Tests

`tests/test_ml_recommender.py` verifies:

- dataset size and unique IDs;
- coordinates and editorial-popularity fields exist;
- scores are bounded, sorted, and equal to the weighted component sum;
- explanations and the "not a live user rating" disclaimer are present;
- different interests produce different rankings;
- rainy weather favours indoor stops;
- tight budgets penalise expensive stops;
- unknown destinations return no invented places;
- the API endpoint works;
- the offline evaluation runs and states its limitations.

Run:

```bash
cd backend
.venv/bin/python -m pytest ../tests/test_ml_recommender.py -q
```

---

## 7. Roadmap

Future work:

1. Replace the editorial prior with a documented, consented signal once real user feedback exists.
2. Add a held-out evaluation set with human relevance labels.
3. Add collaborative filtering only when sufficient interaction data exists.
4. Add route-aware scoring using real travel times.
5. Add a versioned model registry and drift monitoring.
