"""
Feedback Agent
───────────────
Processes explicit user feedback signals (like/dislike/love) and updates
the memory profile accordingly, reinforcing or dampening taste dimensions.
"""

from typing import Dict, Optional
from agents import memory_agent
from data.coffee_db import COFFEE_DB

REINFORCEMENT = 0.15    # How much to shift on positive feedback
DAMPENING    = -0.12    # How much to shift on negative feedback

_coffee_index = {c["id"]: c for c in COFFEE_DB}


def process(user_id: str, coffee_id: str, feedback: str) -> Dict:
    """
    feedback: 'love' | 'like' | 'dislike' | 'skip'
    Returns a dict describing what was updated.
    """
    coffee = _coffee_index.get(coffee_id)
    if not coffee:
        return {"status": "coffee_not_found"}

    tv = coffee["taste_vector"]
    profile = memory_agent.get_profile(user_id)
    current = profile["vector"]

    if feedback in ("love", "like"):
        strength = REINFORCEMENT if feedback == "like" else REINFORCEMENT * 1.5
        delta = {d: min(1.0, current.get(d, 0.0) + tv[d] * strength) for d in tv}
    elif feedback in ("dislike", "skip"):
        delta = {d: max(0.0, current.get(d, 0.0) + tv[d] * DAMPENING) for d in tv}
    else:
        return {"status": "invalid_feedback"}

    # Merge delta back through memory agent's EMA
    memory_agent.update(user_id, delta)

    return {
        "status": "ok",
        "feedback": feedback,
        "coffee": coffee["name"],
        "adjusted_dims": list(tv.keys()),
    }
