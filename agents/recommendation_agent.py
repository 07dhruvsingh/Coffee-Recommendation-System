"""
Recommendation Agent
─────────────────────
Scores the entire coffee database against the blended taste vector
(current query + historical profile) using cosine-like dot-product similarity.
Returns the best-matching coffee with a confidence level.
"""

import math
from typing import Dict, List, Optional, Tuple
from data.coffee_db import COFFEE_DB

TasteVector = Dict[str, float]
DIMENSIONS = ["strength", "bitterness", "sweetness", "acidity", "body", "aroma", "creaminess"]


def _magnitude(v: TasteVector) -> float:
    return math.sqrt(sum(v.get(d, 0) ** 2 for d in DIMENSIONS)) or 1e-9


def _dot(a: TasteVector, b: TasteVector) -> float:
    return sum(a.get(d, 0) * b.get(d, 0) for d in DIMENSIONS)


def _cosine(a: TasteVector, b: TasteVector) -> float:
    return _dot(a, b) / (_magnitude(a) * _magnitude(b))


def score_all(query_vector: TasteVector) -> List[Dict]:
    """Returns a sorted list of all coffees with similarity scores."""
    results = []
    for coffee in COFFEE_DB:
        sim = _cosine(query_vector, coffee["taste_vector"])
        results.append({**coffee, "_score": round(sim, 4)})
    return sorted(results, key=lambda x: x["_score"], reverse=True)


def _confidence(score: float) -> str:
    if score >= 0.90: return "Perfect"
    if score >= 0.78: return "High"
    if score >= 0.60: return "Medium"
    return "Low"


def run(blended_vector: TasteVector) -> Dict:
    """
    Select the best coffee match for a blended taste vector.
    Returns coffee dict augmented with _score and confidence.
    """
    # If query has zero signal → return the universal daily driver
    if all(v == 0.0 for v in blended_vector.values()):
        default = next(c for c in COFFEE_DB if c["id"] == "cappuccino")
        return {**default, "_score": 0.5, "confidence": "Default", "match_pct": 50}

    ranked = score_all(blended_vector)
    best = ranked[0]
    conf = _confidence(best["_score"])
    match_pct = int(best["_score"] * 100)

    return {**best, "confidence": conf, "match_pct": match_pct}


def get_alternatives(blended_vector: TasteVector, exclude_id: str, n: int = 2) -> List[Dict]:
    """Returns n runner-up recommendations excluding the primary pick."""
    ranked = score_all(blended_vector)
    alts = [c for c in ranked if c["id"] != exclude_id][:n]
    return [{**c, "confidence": _confidence(c["_score"]), "match_pct": int(c["_score"] * 100)} for c in alts]
