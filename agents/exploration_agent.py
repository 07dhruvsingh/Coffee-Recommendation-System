"""
Exploration Agent — v3.1
─────────────────────────
Always returns a contextually relevant secondary recommendation from a
different category/flavour space, with an intelligent bridging explanation.
Compares secondary taste vector against primary to articulate the contrast.
"""

import random
from typing import Dict, List, Optional
from data.coffee_db import COFFEE_DB

_CATEGORY_PRIORITY = ["Specialty", "Global", "Cold", "Brewed", "Espresso-Based"]

# Dimension-to-human-word map for bridging explanations
_DIM_WORDS = {
    "strength":   "strength",
    "bitterness": "bitterness",
    "sweetness":  "sweetness",
    "acidity":    "acidity",
    "body":       "body",
    "aroma":      "aromatic complexity",
    "creaminess": "creamy texture",
}

_BRIDGE_TEMPLATES = [
    "If you enjoy {primary}'s {shared}, you'll find {exploration}'s {contrast} takes it in a fascinating new direction.",
    "Both {primary} and {exploration} share {shared}, but {exploration} adds a distinct {contrast} dimension worth exploring.",
    "Similar {shared} profile to your pick, but {exploration} opens up a richer {contrast} experience.",
    "{exploration} brings the same {shared} you appreciate, while introducing an unexpected {contrast}.",
]


def _top_dims(vector: Dict, n: int = 2) -> List[str]:
    return sorted(vector, key=lambda d: vector.get(d, 0), reverse=True)[:n]


def run(user_id: str, primary_id: str, primary_category: str,
        primary_vector: Optional[Dict] = None) -> Optional[Dict]:
    """
    Always returns a secondary exploration coffee from a different category.
    Includes a smart bridging explanation comparing it to the primary.
    """
    # Candidates: different category, different coffee
    candidates = [c for c in COFFEE_DB
                  if c["id"] != primary_id and c["category"] != primary_category]

    if not candidates:
        # Fallback: different coffee, any category
        candidates = [c for c in COFFEE_DB if c["id"] != primary_id]

    if not candidates:
        return None

    # Pick from highest-priority available category
    chosen = None
    for cat in _CATEGORY_PRIORITY:
        tier = [c for c in candidates if c["category"] == cat]
        if tier:
            chosen = random.choice(tier)
            break

    if not chosen:
        chosen = random.choice(candidates)

    # Build intelligent bridging reason
    reason = _build_reason(primary_id, primary_vector, chosen)

    return {
        **chosen,
        "is_exploration": True,
        "exploration_reason": reason,
    }


def _build_reason(primary_id: str, primary_vector: Optional[Dict], exploration: Dict) -> str:
    exp_name = exploration["name"]
    primary_name = next((c["name"] for c in COFFEE_DB if c["id"] == primary_id), "your choice")

    if not primary_vector:
        return f"Broaden your palate with {exp_name} — a distinct experience from the {exploration['category']} world."

    exp_vec = exploration["taste_vector"]

    # Find shared dimensions (both > 0.5)
    shared = [d for d in _DIM_WORDS if primary_vector.get(d, 0) > 0.5 and exp_vec.get(d, 0) > 0.5]
    # Find contrast: high in exploration, lower in primary
    contrast = [d for d in _DIM_WORDS if exp_vec.get(d, 0) > 0.6 and primary_vector.get(d, 0) < 0.5]

    shared_word  = _DIM_WORDS.get(shared[0],  "intensity")  if shared  else "complexity"
    contrast_word = _DIM_WORDS.get(contrast[0], "character") if contrast else "depth"

    template = random.choice(_BRIDGE_TEMPLATES)
    return template.format(
        primary=primary_name,
        exploration=exp_name,
        shared=shared_word,
        contrast=contrast_word,
    )
