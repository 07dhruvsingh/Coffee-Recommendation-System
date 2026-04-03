"""
Formatter Agent — v3.1
────────────────────────
Builds the full UI-ready payload with:
- Structured primary + exploration dual-card response
- Intelligent "why_this_recommendation" explanation engine
- Taste profile bars (animated progress bars for the UI)
- Full bean intelligence
- Radar chart data for sidebar
"""

from typing import Dict, List, Optional

DIMENSIONS = ["strength", "bitterness", "sweetness", "acidity", "body", "aroma", "creaminess"]

# Rich vocabulary for explanation generation
_DIM_DESCRIPTORS = {
    "strength":   ["strong", "intense", "powerful", "bold", "concentrated"],
    "bitterness": ["bitter", "dark-roasted", "robust", "edgy", "sharp"],
    "sweetness":  ["sweet", "caramel-toned", "gently sweet", "dessert-like", "honey-kissed"],
    "acidity":    ["bright", "fruity", "vibrant", "acidic", "citrus-forward"],
    "body":       ["full-bodied", "heavy", "rich", "substantial", "weighty"],
    "aroma":      ["aromatic", "fragrant", "complex", "perfumed", "expressive"],
    "creaminess": ["creamy", "milky", "velvety", "silky", "smooth"],
}

_DIM_LABELS = {
    "strength":   "Strength",
    "bitterness": "Bitterness",
    "sweetness":  "Sweetness",
    "acidity":    "Acidity",
    "body":       "Body",
    "aroma":      "Aroma",
    "creaminess": "Creaminess",
}

# Per-dimension accent colours for the UI bars
_DIM_COLORS = {
    "strength":   "#e8734a",
    "bitterness": "#b06a30",
    "sweetness":  "#d4a840",
    "acidity":    "#6aba70",
    "body":       "#c89040",
    "aroma":      "#9070c8",
    "creaminess": "#5aaad0",
}


def _pick_word(dim: str, value: float) -> str:
    words = _DIM_DESCRIPTORS.get(dim, [dim])
    idx = min(int(value * len(words)), len(words) - 1)
    return words[idx]


def _generate_why(coffee: Dict, query_vector: Dict, profile_vector: Dict,
                  top_prefs: List[Dict]) -> str:
    """
    Generate an intelligent personalised explanation of WHY this coffee
    was chosen, referencing the user's actual taste signals.
    """
    name = coffee.get("name", "this coffee")
    tv = coffee.get("taste_vector", {})

    # Find the dimensions where both query AND coffee score highly (the match drivers)
    match_drivers = [
        d for d in DIMENSIONS
        if query_vector.get(d, 0) > 0.5 and tv.get(d, 0) > 0.55
    ]

    # Find dimensions the coffee introduces that the user didn't explicitly ask for
    discovery_dims = [
        d for d in DIMENSIONS
        if tv.get(d, 0) > 0.7 and query_vector.get(d, 0) < 0.35
    ]

    # Build preference context from profile
    profile_highs = [p["dimension"] for p in top_prefs if p["value"] > 0.4]

    # Sentence construction
    sentences = []

    if match_drivers:
        driver_words = " and ".join(_pick_word(d, tv[d]) for d in match_drivers[:2])
        sentences.append(f"Your query signals a preference for {driver_words} coffee — and **{name}** delivers precisely that.")
    else:
        sentences.append(f"**{name}** is our closest match to your expressed taste preferences.")

    if profile_highs:
        profile_words = ", ".join(d.replace("_", " ") for d in profile_highs[:2])
        sentences.append(f"Your taste memory shows you consistently gravitate toward **{profile_words}** — this recommendation aligns with that pattern.")

    if discovery_dims:
        disc_word = _pick_word(discovery_dims[0], tv[discovery_dims[0]])
        sentences.append(f"As a bonus, this coffee introduces a {disc_word} quality that complements your palate without contradicting it.")

    # Closing barista note
    notes = coffee.get("flavor_notes", [])[:2]
    if notes:
        notes_str = " and ".join(notes)
        sentences.append(f"Expect notes of **{notes_str}** in the cup.")

    return " ".join(sentences)


def _build_taste_bars(coffee_vector: Dict, profile_vector: Dict, query_vector: Dict) -> List[Dict]:
    """Build the animated progress bar data for the taste profile panel."""
    bars = []
    for dim in DIMENSIONS:
        bars.append({
            "dimension": dim,
            "label": _DIM_LABELS[dim],
            "coffee_value":  round(coffee_vector.get(dim, 0), 2),
            "profile_value": round(profile_vector.get(dim, 0), 2),
            "query_value":   round(query_vector.get(dim, 0), 2),
            "color": _DIM_COLORS[dim],
        })
    return bars


def _coffee_card(coffee: Dict, bean: Dict) -> Dict:
    return {
        "id":           coffee["id"],
        "name":         coffee["name"],
        "category":     coffee["category"],
        "emoji":        coffee.get("emoji", "☕"),
        "description":  coffee.get("description", ""),
        "flavor_notes": coffee.get("flavor_notes", []),
        "brew_time":    coffee.get("brew_time", ""),
        "taste_vector": coffee.get("taste_vector", {}),
        "bean": bean,
    }


def run(
    coffee: Dict,
    bean_intelligence: Dict,
    alternatives: List[Dict],
    discovery: Optional[Dict],
    profile_vector: Dict,
    query_vector: Dict,
    top_prefs: List[Dict],
    # New: secondary bean intelligence
    exploration_bean: Optional[Dict] = None,
) -> Dict:
    """Assemble the complete v3.1 UI-ready response payload."""

    # ── Generate intelligent explanation ──
    why = _generate_why(coffee, query_vector, profile_vector, top_prefs)

    # ── Taste profile bars ──
    taste_bars = _build_taste_bars(coffee["taste_vector"], profile_vector, query_vector)

    # ── Radar chart data ──
    taste_radar = {
        "labels": [_DIM_LABELS[d] for d in DIMENSIONS],
        "coffee_values":  [round(coffee["taste_vector"].get(d, 0), 2) for d in DIMENSIONS],
        "profile_values": [round(profile_vector.get(d, 0), 2) for d in DIMENSIONS],
    }

    # ── Primary card ──
    primary_card = {
        **_coffee_card(coffee, bean_intelligence),
        "match":     coffee.get("confidence", "Medium"),
        "match_pct": coffee.get("match_pct", 70),
        "tags":      coffee.get("flavor_notes", [])[:4],
        "why_this_recommendation": why,
    }

    # ── Exploration / secondary card ──
    exploration_card = None
    if discovery:
        exp_bean = exploration_bean or {}
        exploration_card = {
            **_coffee_card(discovery, exp_bean),
            "match":             "Explore",
            "match_pct":         None,
            "tags":              discovery.get("flavor_notes", [])[:4],
            "exploration_reason": discovery.get("exploration_reason", "Something new for your palate."),
        }

    # ── Alternatives (runner-ups) ──
    alts_clean = [
        {
            "id":           a["id"],
            "name":         a["name"],
            "category":     a["category"],
            "confidence":   a["confidence"],
            "match_pct":    a["match_pct"],
            "emoji":        a.get("emoji", "☕"),
            "flavor_notes": a.get("flavor_notes", [])[:3],
        }
        for a in alternatives
    ]

    return {
        "primary":     primary_card,
        "exploration": exploration_card,
        "taste_profile": {
            "bars":   taste_bars,
            "radar":  taste_radar,
        },
        "alternatives":      alts_clean,
        "top_preferences":   top_prefs,
        # Legacy flat fields kept for backward compatibility
        "coffee":            primary_card,
        "match":             primary_card["match"],
        "match_pct":         primary_card["match_pct"],
        "tags":              primary_card["tags"],
        "bean_intelligence": bean_intelligence,
        "taste_radar":       taste_radar,
        "explanation":       why,
        "discovery":         exploration_card,
    }
