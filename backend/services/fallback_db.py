"""
services/fallback_db.py — Fallback wattage & category estimation database.

When Amazon scraping fails to extract power consumption, this module provides
intelligent estimates based on appliance type, size, and brand tier.
It uses a tiered lookup system:
  1. Exact product title keyword match
  2. Category + size/capacity match
  3. Generic category defaults
"""

import re
from typing import Optional, Tuple


# ─────────────────────────────────────────────────────────────
#  KEYWORD → CATEGORY MAPPING
# ─────────────────────────────────────────────────────────────

CATEGORY_KEYWORDS = {
    "AC": ["air conditioner", "ac ", " ac", "split ac", "window ac", "inverter ac", "airconditioner"],
    "Fan": ["ceiling fan", "table fan", "pedestal fan", "exhaust fan", "wall fan", "fan "],
    "Fridge": ["refrigerator", "fridge", "double door", "single door", "side by side", "frost free"],
    "Washing Machine": ["washing machine", "washer", "front load", "top load", "semi-automatic"],
    "TV": ["television", " tv", "smart tv", "led tv", "oled", "qled", "4k tv"],
    "Microwave": ["microwave", "oven", "convection microwave", "solo microwave"],
    "Water Heater": ["geyser", "water heater", "instant water heater", "storage water heater"],
    "Iron": ["clothes iron", "steam iron", "dry iron", "steam press"],
    "Water Purifier": ["water purifier", "ro water", "ro purifier", "uv purifier"],
    "Laptop": ["laptop", "notebook", "gaming laptop"],
    "Desktop": ["desktop", "pc ", "computer "],
    "Monitor": ["monitor", "display screen"],
    "Printer": ["printer", "laser printer", "inkjet printer"],
    "Router": ["wifi router", "router", "modem router"],
    "LED Light": ["led bulb", "led light", "led tube", "led strip", "led lamp"],
    "CFL Light": ["cfl bulb", "cfl light", "cfl lamp"],
    "Mixer/Grinder": ["mixer", "grinder", "blender", "food processor"],
    "Juicer": ["juicer", "juice extractor"],
    "Toaster": ["toaster", "bread toaster", "pop-up toaster"],
    "Coffee Maker": ["coffee maker", "coffee machine", "espresso"],
    "Rice Cooker": ["rice cooker"],
    "Induction Cooktop": ["induction cooktop", "induction stove", "induction hob"],
    "Air Fryer": ["air fryer"],
    "Vacuum Cleaner": ["vacuum cleaner", "robot vacuum", "wet dry vacuum"],
    "Hair Dryer": ["hair dryer", "hair blower"],
    "Inverter/UPS": ["inverter", " ups "],
    "CCTV Camera": ["cctv", "ip camera", "security camera"],
    "Set-top Box": ["set top box", "dth receiver", "dish tv box"],
    "Charger": ["mobile charger", "phone charger", "fast charger"],
}


# ─────────────────────────────────────────────────────────────
#  WATTAGE FALLBACK DATABASE
# Each entry: (pattern_keywords, watts_min, watts_max, watts_default, confidence)
# ─────────────────────────────────────────────────────────────

WATTAGE_RULES = [
    # ── AC ──────────────────────────────────────────────────
    {"category": "AC", "size_pattern": r"0\.8\s*ton",    "watts": 750,  "confidence": 0.80},
    {"category": "AC", "size_pattern": r"1\s*ton",       "watts": 1000, "confidence": 0.85},
    {"category": "AC", "size_pattern": r"1\.2\s*ton",    "watts": 1200, "confidence": 0.85},
    {"category": "AC", "size_pattern": r"1\.5\s*ton",    "watts": 1500, "confidence": 0.85},
    {"category": "AC", "size_pattern": r"2\s*ton",       "watts": 2000, "confidence": 0.85},
    {"category": "AC", "size_pattern": r"2\.5\s*ton",    "watts": 2500, "confidence": 0.80},
    {"category": "AC", "size_pattern": None,             "watts": 1500, "confidence": 0.60},  # default

    # ── Fan ─────────────────────────────────────────────────
    {"category": "Fan", "size_pattern": r"ceiling",      "watts": 75,   "confidence": 0.90},
    {"category": "Fan", "size_pattern": r"table",        "watts": 55,   "confidence": 0.90},
    {"category": "Fan", "size_pattern": r"pedestal",     "watts": 60,   "confidence": 0.90},
    {"category": "Fan", "size_pattern": r"exhaust",      "watts": 30,   "confidence": 0.90},
    {"category": "Fan", "size_pattern": None,            "watts": 60,   "confidence": 0.65},

    # ── Fridge ──────────────────────────────────────────────
    {"category": "Fridge", "size_pattern": r"(\d+)\s*l",
     "watts": None,   # Computed dynamically from litre
     "confidence": 0.80, "litre_formula": True},
    {"category": "Fridge", "size_pattern": r"double door",  "watts": 180,  "confidence": 0.80},
    {"category": "Fridge", "size_pattern": r"single door",  "watts": 100,  "confidence": 0.80},
    {"category": "Fridge", "size_pattern": None,            "watts": 150,  "confidence": 0.60},

    # ── Washing Machine ──────────────────────────────────────
    {"category": "Washing Machine", "size_pattern": r"fully automatic", "watts": 400, "confidence": 0.85},
    {"category": "Washing Machine", "size_pattern": r"semi.automatic",  "watts": 350, "confidence": 0.85},
    {"category": "Washing Machine", "size_pattern": r"front load",      "watts": 500, "confidence": 0.85},
    {"category": "Washing Machine", "size_pattern": r"top load",        "watts": 400, "confidence": 0.85},
    {"category": "Washing Machine", "size_pattern": None,               "watts": 400, "confidence": 0.60},

    # ── TV ──────────────────────────────────────────────────
    {"category": "TV", "size_pattern": r"24|22|20\s*inch",  "watts": 30,   "confidence": 0.85},
    {"category": "TV", "size_pattern": r"32\s*inch",        "watts": 50,   "confidence": 0.85},
    {"category": "TV", "size_pattern": r"40|42|43\s*inch",  "watts": 80,   "confidence": 0.85},
    {"category": "TV", "size_pattern": r"49|50\s*inch",     "watts": 100,  "confidence": 0.85},
    {"category": "TV", "size_pattern": r"55\s*inch",        "watts": 120,  "confidence": 0.85},
    {"category": "TV", "size_pattern": r"65\s*inch",        "watts": 150,  "confidence": 0.85},
    {"category": "TV", "size_pattern": None,                "watts": 80,   "confidence": 0.60},

    # ── Microwave ────────────────────────────────────────────
    {"category": "Microwave", "size_pattern": r"solo",       "watts": 700,  "confidence": 0.85},
    {"category": "Microwave", "size_pattern": r"grill",      "watts": 900,  "confidence": 0.85},
    {"category": "Microwave", "size_pattern": r"convection", "watts": 1100, "confidence": 0.85},
    {"category": "Microwave", "size_pattern": None,          "watts": 800,  "confidence": 0.60},

    # ── Water Heater ─────────────────────────────────────────
    {"category": "Water Heater", "size_pattern": r"instant",  "watts": 3000, "confidence": 0.85},
    {"category": "Water Heater", "size_pattern": r"storage",  "watts": 2000, "confidence": 0.85},
    {"category": "Water Heater", "size_pattern": None,        "watts": 2500, "confidence": 0.60},

    # ── Misc ─────────────────────────────────────────────────
    {"category": "Iron",           "size_pattern": None, "watts": 1000, "confidence": 0.80},
    {"category": "Water Purifier", "size_pattern": None, "watts": 50,   "confidence": 0.80},
    {"category": "Laptop",         "size_pattern": None, "watts": 65,   "confidence": 0.75},
    {"category": "Desktop",        "size_pattern": None, "watts": 300,  "confidence": 0.70},
    {"category": "Monitor",        "size_pattern": None, "watts": 25,   "confidence": 0.75},
    {"category": "LED Light",      "size_pattern": None, "watts": 9,    "confidence": 0.85},
    {"category": "CFL Light",      "size_pattern": None, "watts": 23,   "confidence": 0.85},
    {"category": "Mixer/Grinder",  "size_pattern": None, "watts": 750,  "confidence": 0.85},
    {"category": "Induction Cooktop", "size_pattern": None, "watts": 1500, "confidence": 0.85},
    {"category": "Air Fryer",      "size_pattern": None, "watts": 1500, "confidence": 0.85},
    {"category": "Vacuum Cleaner", "size_pattern": None, "watts": 1200, "confidence": 0.80},
    {"category": "Hair Dryer",     "size_pattern": None, "watts": 1200, "confidence": 0.85},
    {"category": "Toaster",        "size_pattern": None, "watts": 800,  "confidence": 0.85},
    {"category": "Coffee Maker",   "size_pattern": None, "watts": 900,  "confidence": 0.85},
    {"category": "Rice Cooker",    "size_pattern": None, "watts": 500,  "confidence": 0.85},
    {"category": "Juicer",         "size_pattern": None, "watts": 400,  "confidence": 0.85},
    {"category": "Printer",        "size_pattern": None, "watts": 30,   "confidence": 0.70},
    {"category": "Router",         "size_pattern": None, "watts": 15,   "confidence": 0.80},
    {"category": "CCTV Camera",    "size_pattern": None, "watts": 10,   "confidence": 0.80},
    {"category": "Set-top Box",    "size_pattern": None, "watts": 25,   "confidence": 0.80},
]


def detect_category(text: str) -> Optional[str]:
    """
    Detects appliance category from a product title or description.
    Returns the best matching category or None.
    """
    text_lower = text.lower()

    # Score each category by number of keyword hits
    best_cat = None
    best_score = 0

    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text_lower)
        if score > best_score:
            best_score = score
            best_cat = category

    return best_cat if best_score > 0 else "Other"


def estimate_watts_from_text(text: str, category: Optional[str] = None) -> Tuple[float, float, str]:
    """
    Estimates appliance power consumption from product title/description.

    Args:
        text: Combined product title + description text
        category: Pre-detected category (optional)

    Returns:
        Tuple of (watts, confidence_score, estimation_method)
        - watts: estimated power in Watts
        - confidence: 0.0–1.0 confidence score
        - method: 'scraped', 'rule_based', 'default'
    """
    text_lower = text.lower()

    # ── Step 1: Try to extract wattage directly from text ────
    watt_patterns = [
        r"(\d+(?:\.\d+)?)\s*w(?:att)?s?\b",            # 1500W / 1500 watts
        r"power\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*w",       # power: 1500W
        r"rated\s*power\s*[:\-]?\s*(\d+(?:\.\d+)?)",   # rated power: 1500
        r"input\s*power\s*[:\-]?\s*(\d+(?:\.\d+)?)",   # input power: 1500
        r"consump[a-z]*\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*w",  # consumption: 1500W
    ]

    for pattern in watt_patterns:
        match = re.search(pattern, text_lower)
        if match:
            watts = float(match.group(1))
            # Sanity check: ignore unrealistic values
            if 1 <= watts <= 20000:
                return watts, 0.95, "scraped"

    # ── Step 2: Detect category if not provided ──────────────
    if not category:
        category = detect_category(text_lower)

    # ── Step 3: Rule-based estimation by category + size ─────
    category_rules = [r for r in WATTAGE_RULES if r["category"] == category]

    for rule in category_rules:
        pattern = rule.get("size_pattern")
        if pattern is None:
            continue  # Skip default rules for now (used as fallback below)

        if re.search(pattern, text_lower):
            # Handle fridge litre-based calculation
            if rule.get("litre_formula"):
                litre_match = re.search(r"(\d+)\s*l(?:itre)?", text_lower)
                if litre_match:
                    litres = int(litre_match.group(1))
                    # Industry estimate: ~0.4W per litre for modern frost-free
                    watts = round(litres * 0.4 + 50)
                    return watts, 0.78, "rule_based"

            return rule["watts"], rule["confidence"], "rule_based"

    # ── Step 4: Use default for category ────────────────────
    for rule in category_rules:
        if rule.get("size_pattern") is None:
            return rule["watts"], rule["confidence"], "default"

    # ── Step 5: Absolute fallback ────────────────────────────
    return 100.0, 0.30, "unknown"


def get_category_from_name(name: str) -> str:
    """Quick category detection from an appliance name string."""
    return detect_category(name) or "Other"
