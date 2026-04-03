"""
Memory Agent
─────────────
Maintains a persistent in-process taste profile per user.
Profile is a Exponential Moving Average of past taste vectors (recency-weighted).
"""

from typing import Dict, Optional
from copy import deepcopy

TasteVector = Dict[str, float]

DIMENSIONS = ["strength", "bitterness", "sweetness", "acidity", "body", "aroma", "creaminess"]
ALPHA = 0.35       # EMA weight for new observations (higher = faster learning)

_profiles: Dict[str, Dict] = {}   # user_id → {vector, history, turn_count}


def _empty_profile() -> Dict:
    return {
        "vector": {d: 0.0 for d in DIMENSIONS},
        "history": [],
        "turn_count": 0,
    }


def get_profile(user_id: str) -> Dict:
    """Returns the full profile for a user (creates empty if new)."""
    if user_id not in _profiles:
        _profiles[user_id] = _empty_profile()
    return deepcopy(_profiles[user_id])


def update(user_id: str, new_vector: TasteVector) -> TasteVector:
    """
    EMA-blends the new taste vector into the user's persistent profile.
    Returns the updated combined vector.
    """
    if user_id not in _profiles:
        _profiles[user_id] = _empty_profile()

    profile = _profiles[user_id]
    existing = profile["vector"]
    turn = profile["turn_count"]

    # On first turn, initialise directly from new vector
    if turn == 0:
        merged = {d: v for d, v in new_vector.items()}
    else:
        merged = {}
        for dim in DIMENSIONS:
            old_val = existing.get(dim, 0.0)
            new_val = new_vector.get(dim, 0.0)
            # Only blend dimensions that carry signal from the new query
            if new_val > 0.0:
                merged[dim] = round(ALPHA * new_val + (1 - ALPHA) * old_val, 3)
            else:
                merged[dim] = round(old_val, 3)

    profile["vector"] = merged
    profile["turn_count"] += 1
    profile["history"].append(deepcopy(new_vector))

    return deepcopy(merged)


def get_top_preferences(user_id: str, n: int = 3) -> list:
    """Returns the top-n taste dimensions sorted by profile strength."""
    profile = get_profile(user_id)
    vec = profile["vector"]
    sorted_dims = sorted(vec.items(), key=lambda x: x[1], reverse=True)
    return [{"dimension": d, "value": round(v, 2)} for d, v in sorted_dims[:n] if v > 0.1]
