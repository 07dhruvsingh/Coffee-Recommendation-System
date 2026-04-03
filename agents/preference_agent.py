"""
Preference Agent
─────────────────
Parses natural language query and extracts a normalised taste vector.
Uses keyword-signal mapping + intensity modifiers (very, super, slightly, etc.)
"""

import re
from typing import Dict, List, Tuple

TasteVector = Dict[str, float]

# ── Keyword → taste dimension mapping (keyword: {dimension: signal_strength}) ──
SIGNALS: Dict[str, Dict[str, float]] = {
    # Strength
    "strong":       {"strength": 0.9},
    "intense":      {"strength": 0.95, "bitterness": 0.7},
    "bold":         {"strength": 0.85, "body": 0.8},
    "powerful":     {"strength": 0.90},
    "concentrated": {"strength": 1.0, "body": 0.9},
    "weak":         {"strength": -0.8},
    "light":        {"strength": -0.6, "body": -0.5, "acidity": 0.3},
    "mild":         {"strength": -0.4, "bitterness": -0.4},
    "gentle":       {"strength": -0.5, "bitterness": -0.5},

    # Bitterness
    "bitter":       {"bitterness": 0.9, "strength": 0.3},
    "dark":         {"bitterness": 0.8, "strength": 0.7, "body": 0.7},
    "roasted":      {"bitterness": 0.7, "aroma": 0.6},
    "smoky":        {"bitterness": 0.6, "aroma": 0.7, "body": 0.7},
    "earthy":       {"bitterness": 0.5, "body": 0.7, "aroma": 0.6},

    # Sweetness
    "sweet":        {"sweetness": 0.9, "bitterness": -0.3},
    "dessert":      {"sweetness": 0.95, "creaminess": 0.6},
    "caramel":      {"sweetness": 0.8, "aroma": 0.6},
    "chocolate":    {"sweetness": 0.6, "bitterness": 0.4, "aroma": 0.7},
    "chocolatey":   {"sweetness": 0.6, "bitterness": 0.4, "aroma": 0.7},
    "vanilla":      {"sweetness": 0.75, "creaminess": 0.5},
    "honey":        {"sweetness": 0.85, "acidity": 0.2},
    "sugary":       {"sweetness": 1.0},
    "not sweet":    {"sweetness": -0.7},
    "unsweetened":  {"sweetness": -0.8},

    # Acidity
    "fruity":       {"acidity": 0.8, "sweetness": 0.4, "aroma": 0.7},
    "bright":       {"acidity": 0.75, "strength": -0.2},
    "acidic":       {"acidity": 0.90},
    "citrus":       {"acidity": 0.85, "aroma": 0.6},
    "floral":       {"acidity": 0.6, "aroma": 0.9, "sweetness": 0.4},
    "berry":        {"acidity": 0.7, "sweetness": 0.5, "aroma": 0.8},
    "wine":         {"acidity": 0.75, "body": 0.6, "aroma": 0.85},
    "tangy":        {"acidity": 0.80},
    "low acid":     {"acidity": -0.7},

    # Body
    "full":         {"body": 0.9, "strength": 0.4},
    "heavy":        {"body": 0.95, "strength": 0.5},
    "smooth":       {"body": 0.6, "bitterness": -0.4, "creaminess": 0.4},
    "silky":        {"body": 0.7, "creaminess": 0.7},
    "thin":         {"body": -0.7},
    "watery":       {"body": -0.8, "strength": -0.5},
    "thick":        {"body": 0.90},

    # Aroma
    "aromatic":     {"aroma": 0.9},
    "fragrant":     {"aroma": 0.85},
    "nutty":        {"aroma": 0.65, "sweetness": 0.3},
    "spicy":        {"aroma": 0.7, "bitterness": 0.4},
    "complex":      {"aroma": 0.8, "acidity": 0.4, "body": 0.5},

    # Creaminess / Milk
    "creamy":       {"creaminess": 0.9, "sweetness": 0.3},
    "milky":        {"creaminess": 0.85, "sweetness": 0.4, "strength": -0.3},
    "velvety":      {"creaminess": 0.90, "body": 0.7},
    "frothy":       {"creaminess": 0.8},
    "no milk":      {"creaminess": -0.9},
    "black":        {"creaminess": -0.8, "bitterness": 0.4},

    # Common patterns
    "cold":         {"sweetness": 0.2, "bitterness": -0.2, "creaminess": 0.1},
    "iced":         {"sweetness": 0.2, "acidity": 0.3},
    "refreshing":   {"acidity": 0.45, "sweetness": 0.3, "body": -0.3},
    "exotic":       {"aroma": 0.8, "acidity": 0.7},
    "traditional":  {"strength": 0.6, "body": 0.6},
}

# Intensity modifiers
INTENSIFIERS = {
    "very":     1.3,
    "super":    1.5,
    "extremely": 1.6,
    "slightly": 0.5,
    "a bit":    0.5,
    "somewhat": 0.6,
    "not":     -1.0,
    "less":    -0.5,
    "more":     1.2,
    "really":   1.3,
}


def run(query: str) -> TasteVector:
    """Extract a taste vector from the user's natural language query."""
    text = query.lower()
    accumulated: Dict[str, List[float]] = {k: [] for k in
        ["strength", "bitterness", "sweetness", "acidity", "body", "aroma", "creaminess"]}

    # Check multi-word signals first
    for phrase, dims in SIGNALS.items():
        if phrase in text:
            # Check for intensity modifier before the phrase
            modifier = 1.0
            for word, mult in INTENSIFIERS.items():
                if f"{word} {phrase}" in text:
                    modifier = mult
                    break

            for dim, val in dims.items():
                final = max(-1.0, min(1.0, val * modifier))
                accumulated[dim].append(final)

    # Build vector by averaging signals per dimension
    vector: TasteVector = {}
    for dim, vals in accumulated.items():
        if vals:
            raw = sum(vals) / len(vals)
            vector[dim] = round(max(0.0, min(1.0, raw)), 3)
        else:
            vector[dim] = 0.0

    return vector
