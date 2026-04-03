"""
Bean Intelligence Agent
────────────────────────
Enriches the recommendation with detailed bean intelligence:
roast level guidance, origin story, processing method, and tasting notes.
"""

from typing import Dict

ROAST_PROFILES = {
    "Light":        {"temp_c": "195–205°C", "character": "Bright acid, floral, fruity, preserves origin terroir", "caffeine": "Slightly higher"},
    "Light-Medium": {"temp_c": "205–215°C", "character": "Balanced brightness, emerging sweetness, complex", "caffeine": "High"},
    "Medium":       {"temp_c": "210–220°C", "character": "Balanced body, caramel sweetness, reduced acid", "caffeine": "Standard"},
    "Medium-Dark":  {"temp_c": "220–230°C", "character": "Bold body, bittersweet chocolate, low acid", "caffeine": "Moderate"},
    "Dark":         {"temp_c": "230–245°C", "character": "Smoky, full body, bitter finish, oils on surface", "caffeine": "Lower"},
    "Very Dark":    {"temp_c": "245°C+",    "character": "Intense smoke, maximum bitterness, minimal origin character", "caffeine": "Lowest"},
}

PROCESS_DESCRIPTIONS = {
    "Washed":           "Fruit removed before drying → clean, bright, origin-forward cup.",
    "Natural":          "Dried whole-fruit → rich, fruity, full-body, natural sweetness.",
    "Honey":            "Partial fruit left on bean → balanced sweetness + clarity.",
    "Wet-Hulled":       "Indonesian method → earthy, full-body, low acid, heavy cup.",
    "Natural Washed":   "Best of both: clarity of washed + fruit richness of natural.",
    "Anaerobic Fermentation": "Sealed-tank fermentation → complex, wild, wine-like, exotic.",
    "Monsooned":        "Exposed to monsoon winds → swells beans, reduces acid, adds earthiness.",
}

BEAN_TYPE_INFO = {
    "Arabica":            "C. arabica — 60-70% of global supply. Higher acidity, complex aromatics, lower caffeine. Grown at altitude.",
    "Robusta":            "C. canephora — Stronger, earthier, higher caffeine (2x Arabica). Crema-rich for espresso.",
    "Arabica / Robusta Blend": "Blend harnesses Arabica's complexity with Robusta's crema and caffeine kick.",
    "Arabica + Robusta Blend": "Engineered balance: Arabica sweetness and complexity + Robusta body and bite.",
    "Arabica Blend":      "Multi-origin Arabica blend for consistency and balanced complexity.",
    "Single Origin Arabica": "From a single farm or region — unique terroir expression, full traceability.",
    "Heirloom Arabica":   "Ancient wild varieties from Ethiopia — the most biodiverse, complex coffee genetics on earth.",
    "Geisha Arabica (Single Origin)": "Panama Geisha — the world's most prized variety, commands $100s per pound at auction.",
    "Robusta + Chicory Blend": "South Indian tradition — Robusta depth plus chicory's woody bitterness and aroma.",
    "Arabica (Fine Ground)": "Extremely fine grind required for Turkish preparation — nearly powder consistency.",
    "Arabica (Anaerobic Washed)": "Regular Arabica beans processed through oxygen-deprived fermentation tanks.",
}


def run(coffee: Dict) -> Dict:
    """Enrich the coffee recommendation with full bean intelligence."""
    bean = coffee.get("bean", {})
    roast = bean.get("roast", "Medium")
    process = bean.get("process", "Washed")
    bean_type = bean.get("type", "Arabica")

    roast_info = ROAST_PROFILES.get(roast, ROAST_PROFILES["Medium"])
    process_desc = PROCESS_DESCRIPTIONS.get(process, "Specialty processing method.")
    type_info = BEAN_TYPE_INFO.get(bean_type, "Premium coffee bean cultivar.")

    return {
        "type": bean_type,
        "type_info": type_info,
        "origin": bean.get("origin", "Unknown"),
        "roast": roast,
        "roast_character": roast_info["character"],
        "roast_temp": roast_info["temp_c"],
        "caffeine_note": roast_info["caffeine"],
        "process": process,
        "process_description": process_desc,
        "notes": bean.get("notes", []),
    }
