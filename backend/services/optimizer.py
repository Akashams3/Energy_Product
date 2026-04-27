"""
services/optimizer.py — Smart scheduling engine for WattWise AI.

Takes the user's list of appliances, budget, cost per unit, and preferences,
then generates an optimized usage schedule that:
  1. Stays within the monthly electricity budget
  2. Respects user's stated preferences (time-of-use, priority appliances)
  3. Supports "Comfort", "Savings", and "Balanced" modes
  4. Provides explainable reasons for each allocation

Algorithm:
  - Constraint-based greedy allocation with priority scoring
  - Preferences parsed via keyword detection (NLP-lite)
  - Time slot assignment based on appliance category + preference text
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
#  CONSTANTS & DEFAULTS
# ─────────────────────────────────────────────────────────────

DAYS_PER_MONTH = 30

# Default priority weights per category (higher = more important)
CATEGORY_PRIORITY = {
    "Fridge": 10,           # Fridge runs 24/7 — always highest priority
    "Water Purifier": 9,
    "Router": 8,
    "Set-top Box": 7,
    "LED Light": 7,
    "CFL Light": 6,
    "Fan": 6,
    "TV": 5,
    "Laptop": 5,
    "Desktop": 4,
    "Monitor": 4,
    "AC": 4,
    "Washing Machine": 3,
    "Microwave": 3,
    "Water Heater": 3,
    "Induction Cooktop": 3,
    "Rice Cooker": 3,
    "Mixer/Grinder": 3,
    "Coffee Maker": 2,
    "Toaster": 2,
    "Iron": 2,
    "Air Fryer": 2,
    "Vacuum Cleaner": 1,
    "Hair Dryer": 1,
    "Juicer": 1,
    "Other": 3,
}

# Max daily hours an appliance can realistically run
CATEGORY_MAX_HOURS = {
    "Fridge": 24,
    "Water Purifier": 8,
    "Router": 24,
    "Set-top Box": 8,
    "LED Light": 12,
    "CFL Light": 10,
    "Fan": 18,
    "TV": 8,
    "Laptop": 10,
    "Desktop": 8,
    "Monitor": 8,
    "AC": 10,
    "Washing Machine": 2,
    "Microwave": 1,
    "Water Heater": 2,
    "Induction Cooktop": 2,
    "Rice Cooker": 1,
    "Mixer/Grinder": 0.5,
    "Coffee Maker": 1,
    "Toaster": 0.5,
    "Iron": 1,
    "Air Fryer": 1,
    "Vacuum Cleaner": 1,
    "Hair Dryer": 0.5,
    "Juicer": 0.5,
    "Other": 4,
}

# Suggested daily hours (balanced mode baseline)
CATEGORY_SUGGESTED_HOURS = {
    "Fridge": 24,
    "Water Purifier": 4,
    "Router": 24,
    "Set-top Box": 4,
    "LED Light": 6,
    "CFL Light": 5,
    "Fan": 8,
    "TV": 4,
    "Laptop": 6,
    "Desktop": 5,
    "Monitor": 5,
    "AC": 6,
    "Washing Machine": 1,
    "Microwave": 0.5,
    "Water Heater": 1,
    "Induction Cooktop": 1,
    "Rice Cooker": 0.5,
    "Mixer/Grinder": 0.25,
    "Coffee Maker": 0.5,
    "Toaster": 0.25,
    "Iron": 0.5,
    "Air Fryer": 0.5,
    "Vacuum Cleaner": 0.5,
    "Hair Dryer": 0.25,
    "Juicer": 0.25,
    "Other": 2,
}

# Time-slot preferences by appliance category
CATEGORY_TIME_SLOTS = {
    "AC": ["7 PM – 9 PM", "9 PM – 11 PM"],
    "Fan": ["6 AM – 9 AM", "12 PM – 2 PM"],
    "Fridge": ["12 AM – 12 AM (continuous)"],
    "Water Heater": ["6 AM – 7 AM", "7 PM – 8 PM"],
    "Washing Machine": ["10 AM – 11 AM"],
    "Microwave": ["8 AM – 8:30 AM", "1 PM – 1:30 PM"],
    "TV": ["8 PM – 10 PM"],
    "Laptop": ["9 AM – 12 PM", "2 PM – 5 PM"],
    "LED Light": ["6 PM – 10 PM"],
    "CFL Light": ["6 PM – 10 PM"],
    "Iron": ["9 AM – 10 AM"],
    "Induction Cooktop": ["7 AM – 8 AM", "1 PM – 2 PM"],
    "Mixer/Grinder": ["8 AM – 8:15 AM", "1 PM – 1:15 PM"],
    "Other": ["Flexible"],
}


# ─────────────────────────────────────────────────────────────
#  PREFERENCE PARSER
# ─────────────────────────────────────────────────────────────

def parse_preferences(pref_text: str) -> Dict[str, Any]:
    """
    Parses free-text preference string into structured hints.

    Returns:
        dict with:
          - priority_boosts: {category: boost_score} — categories to prefer
          - time_overrides: {category: [time_slots]} — custom time slots
          - avoid_categories: [categories] — categories to minimize
    """
    text = pref_text.lower() if pref_text else ""
    hints = {
        "priority_boosts": {},
        "time_overrides": {},
        "avoid_categories": [],
    }

    if not text.strip():
        return hints

    # ── 1. Detect "use X at night/morning/afternoon" ─────────
    time_keywords = {
        "night": ["9 PM – 11 PM", "11 PM – 1 AM"],
        "evening": ["6 PM – 9 PM", "9 PM – 11 PM"],
        "morning": ["6 AM – 9 AM", "9 AM – 12 PM"],
        "afternoon": ["12 PM – 2 PM", "2 PM – 5 PM"],
        "day": ["9 AM – 12 PM", "12 PM – 2 PM"],
    }

    for time_word, slots in time_keywords.items():
        if time_word in text:
            # Find which appliance category is mentioned nearby
            for cat in CATEGORY_PRIORITY:
                cat_aliases = [cat.lower(), cat.lower().replace("/", " ")]
                for alias in cat_aliases:
                    if alias in text:
                        hints["time_overrides"][cat] = slots
                        hints["priority_boosts"][cat] = hints["priority_boosts"].get(cat, 0) + 2
                        break

    # ── 2. Detect "mostly X" → boost priority ───────────────
    mostly_match = re.findall(r"mostly\s+(\w+)", text)
    for word in mostly_match:
        for cat in CATEGORY_PRIORITY:
            if word in cat.lower():
                hints["priority_boosts"][cat] = hints["priority_boosts"].get(cat, 0) + 3
                break

    # ── 3. Detect "avoid/less/minimize X" → penalize ────────
    avoid_patterns = [r"avoid\s+(\w+)", r"less\s+(\w+)", r"minimize\s+(\w+)", r"reduce\s+(\w+)"]
    for pattern in avoid_patterns:
        matches = re.findall(pattern, text)
        for word in matches:
            for cat in CATEGORY_PRIORITY:
                if word in cat.lower():
                    hints["avoid_categories"].append(cat)
                    break

    return hints


# ─────────────────────────────────────────────────────────────
#  SCHEDULING ALGORITHM
# ─────────────────────────────────────────────────────────────

def compute_schedule(
    appliances: List[Dict[str, Any]],
    monthly_budget: float,
    cost_per_unit: float,
    preferences_text: str = "",
    mode: str = "balanced",
) -> Dict[str, Any]:
    """
    Core scheduling engine. Returns a full schedule response dict.

    Args:
        appliances:       List of appliance dicts with id, name, category, power_watts, room
        monthly_budget:   ₹ per month budget
        cost_per_unit:    ₹ per kWh
        preferences_text: Free-text user preferences
        mode:             'comfort' | 'savings' | 'balanced'

    Returns:
        Dict matching ScheduleResponse schema fields
    """
    if not appliances:
        return _empty_schedule_response(monthly_budget, mode)

    # ── Parse preferences ────────────────────────────────────
    preferences = parse_preferences(preferences_text)

    # ── Mode multipliers for suggested hours ─────────────────
    mode_multiplier = {"comfort": 1.4, "balanced": 1.0, "savings": 0.65}.get(mode, 1.0)

    # ── Compute total budget in kWh ─────────────────────────
    max_kwh = monthly_budget / cost_per_unit
    remaining_kwh = max_kwh

    # ── Build priority-sorted appliance list ─────────────────
    scored = []
    for app in appliances:
        cat = app.get("category", "Other")
        base_priority = CATEGORY_PRIORITY.get(cat, 3)
        boost = preferences["priority_boosts"].get(cat, 0)
        penalty = -5 if cat in preferences["avoid_categories"] else 0
        final_priority = base_priority + boost + penalty

        scored.append({
            **app,
            "priority": final_priority,
            "max_hours": CATEGORY_MAX_HOURS.get(cat, 4),
            "suggested_hours": CATEGORY_SUGGESTED_HOURS.get(cat, 2),
        })

    # Sort by priority descending (fridges, routers first)
    scored.sort(key=lambda x: x["priority"], reverse=True)

    # ── Greedy allocation ────────────────────────────────────
    schedule_items = []
    total_units = 0.0
    total_cost = 0.0

    for app in scored:
        cat = app.get("category", "Other")
        power_kw = app["power_watts"] / 1000  # Convert W → kW

        # Compute desired hours (mode-adjusted)
        desired_daily = app["suggested_hours"] * mode_multiplier
        desired_daily = min(desired_daily, app["max_hours"])

        # Compute kWh for desired hours
        desired_monthly_kwh = power_kw * desired_daily * DAYS_PER_MONTH

        # Determine allocated hours based on remaining budget
        if power_kw == 0:
            allocated_daily = 0.0
            reason = "Appliance has 0W power — no scheduling needed."
            why_not_more = "N/A"
        elif remaining_kwh <= 0:
            allocated_daily = 0.0
            reason = "Budget exhausted — no further allocation possible."
            why_not_more = "Budget has been fully consumed by higher-priority appliances."
        else:
            # Max hours we can afford given remaining budget
            max_affordable_daily = (remaining_kwh / DAYS_PER_MONTH) / power_kw

            # Check time override from preferences
            if cat in preferences.get("time_overrides", {}):
                # User specified a time — adjust suggested hours based on slot count
                slots = preferences["time_overrides"][cat]
                hours_from_prefs = len(slots) * 2  # Rough: 2 hrs per slot
                desired_daily = min(hours_from_prefs, app["max_hours"])

            allocated_daily = min(desired_daily, max_affordable_daily, app["max_hours"])
            allocated_daily = round(allocated_daily, 1)

            # Generate explanation
            reason, why_not_more = _generate_explanation(
                app, allocated_daily, desired_daily, max_affordable_daily,
                remaining_kwh, monthly_budget, mode, preferences
            )

        # Calculate actual consumption
        monthly_kwh = round(power_kw * allocated_daily * DAYS_PER_MONTH, 2)
        monthly_cost_item = round(monthly_kwh * cost_per_unit, 2)

        remaining_kwh -= monthly_kwh
        total_units += monthly_kwh
        total_cost += monthly_cost_item

        # Get time slots (with preference override)
        if cat in preferences.get("time_overrides", {}):
            time_slots = preferences["time_overrides"][cat]
        else:
            time_slots = _get_time_slots(cat, allocated_daily)

        schedule_items.append({
            "appliance_id": app["id"],
            "appliance_name": app["name"],
            "category": cat,
            "room": app.get("room", "Unassigned"),
            "power_watts": app["power_watts"],
            "daily_hours": allocated_daily,
            "time_slots": time_slots,
            "monthly_units": monthly_kwh,
            "monthly_cost": monthly_cost_item,
            "explanation": reason,
            "why_not_more": why_not_more,
        })

    total_cost = round(total_cost, 2)
    total_units = round(total_units, 2)
    savings = round(monthly_budget - total_cost, 2)
    utilization_pct = round((total_cost / monthly_budget) * 100, 1) if monthly_budget > 0 else 0

    trade_offs = _generate_trade_offs(schedule_items, monthly_budget, mode, preferences)
    summary = _generate_summary(total_cost, monthly_budget, total_units, savings, mode, len(appliances))

    return {
        "schedule": schedule_items,
        "total_daily_hours": round(sum(i["daily_hours"] for i in schedule_items), 1),
        "total_monthly_units": total_units,
        "total_monthly_cost": total_cost,
        "budget": monthly_budget,
        "budget_utilization_pct": utilization_pct,
        "savings": savings,
        "mode": mode,
        "summary": summary,
        "trade_offs": trade_offs,
    }


# ─────────────────────────────────────────────────────────────
#  EXPLANATION GENERATORS
# ─────────────────────────────────────────────────────────────

def _generate_explanation(
    app: Dict,
    allocated: float,
    desired: float,
    max_affordable: float,
    remaining_kwh: float,
    budget: float,
    mode: str,
    preferences: Dict,
) -> Tuple[str, str]:
    """
    Generates human-readable explanation and 'why not more' text
    for a specific appliance allocation.
    """
    cat = app.get("category", "Other")
    name = app.get("name", "Appliance")
    watts = app.get("power_watts", 0)

    mode_label = {"comfort": "Comfort", "savings": "Savings", "balanced": "Balanced"}[mode]

    # Determine primary reason for allocation
    if allocated == 0:
        reason = f"⛔ {name} received 0 hours. The budget has been fully utilized by higher-priority appliances."
        why_not_more = "Budget is fully consumed. Consider increasing your budget to accommodate this appliance."
    elif allocated < desired - 0.01:
        # Was limited — explain why
        if max_affordable < desired:
            reason = (
                f"📊 {name} was allocated {allocated}h/day (desired: {desired}h). "
                f"At {watts}W, running it longer would exceed your remaining ₹{budget:.0f} budget. "
                f"{mode_label} mode allows moderate usage while protecting the budget."
            )
            why_not_more = (
                f"Running {name} for {desired}h/day would cost ₹{round((watts/1000)*desired*30*5.5, 0):.0f}/month "
                f"from this appliance alone. Only {remaining_kwh:.1f} kWh of budget remained before this allocation."
            )
        elif cat in preferences.get("avoid_categories", []):
            reason = (
                f"⬇️ {name} was deprioritized based on your preference to reduce {cat} usage. "
                f"Allocated {allocated}h/day within savings constraints."
            )
            why_not_more = f"Your preferences indicate you want less {cat} usage. Increase to 'Comfort' mode to get more hours."
        else:
            reason = (
                f"✅ {name} was capped at the realistic maximum of {allocated}h/day for a {cat}. "
                f"This matches standard household usage patterns."
            )
            why_not_more = f"The suggested cap of {app['max_hours']}h/day for {cat} is already a realistic maximum."
    else:
        # Full allocation
        if cat in preferences.get("time_overrides", {}):
            reason = (
                f"✅ {name} received full allocation of {allocated}h/day, scheduled as per your preference "
                f"(time-specific usage request honored)."
            )
        elif cat == "Fridge":
            reason = "🔌 Fridge runs continuously 24/7. It is a non-negotiable essential — always fully allocated."
        elif cat == "Router":
            reason = "🌐 Router runs 24/7. Allocated full-time as it is a low-power essential device."
        else:
            reason = (
                f"✅ {name} received its full suggested allocation of {allocated}h/day. "
                f"Budget is sufficient to support this usage in {mode_label} mode."
            )
        why_not_more = (
            f"{allocated}h/day is already the standard recommended usage for {cat}. "
            "More hours would not align with typical household patterns."
        )

    return reason, why_not_more


def _get_time_slots(category: str, daily_hours: float) -> List[str]:
    """Returns suggested time slots for a category given the allocated hours."""
    default_slots = CATEGORY_TIME_SLOTS.get(category, ["Flexible"])

    if daily_hours == 0:
        return ["Not scheduled"]
    if daily_hours >= 24:
        return ["12 AM – 12 AM (continuous)"]

    # Return up to 2 time slots from the category defaults
    return default_slots[:2] if len(default_slots) > 1 else default_slots


def _generate_trade_offs(
    schedule: List[Dict],
    budget: float,
    mode: str,
    preferences: Dict,
) -> List[str]:
    """Generates a list of trade-off statements for the summary dashboard."""
    trade_offs = []

    zeroed = [s for s in schedule if s["daily_hours"] == 0]
    limited = [s for s in schedule if 0 < s["daily_hours"] < CATEGORY_SUGGESTED_HOURS.get(s["category"], 2) - 0.01]

    if zeroed:
        names = ", ".join([i["appliance_name"][:20] for i in zeroed[:3]])
        trade_offs.append(f"⚠️ {names} could not be scheduled — budget was exhausted by higher-priority appliances.")

    if limited:
        limited_names = ", ".join([f"{i['appliance_name'][:15]} ({i['daily_hours']}h)" for i in limited[:3]])
        trade_offs.append(f"📉 Reduced hours applied to: {limited_names} to stay within budget.")

    if mode == "savings":
        trade_offs.append("💸 Savings mode is active — all appliances run at 65% of standard suggested hours.")
    elif mode == "comfort":
        trade_offs.append("😌 Comfort mode is active — appliances run at up to 140% of standard hours.")

    if preferences.get("avoid_categories"):
        avoided = ", ".join(preferences["avoid_categories"][:3])
        trade_offs.append(f"📋 Preference detected: reduced priority for {avoided}.")

    if not trade_offs:
        trade_offs.append("✅ All appliances scheduled within budget — no significant trade-offs.")

    return trade_offs


def _generate_summary(
    total_cost: float,
    budget: float,
    total_units: float,
    savings: float,
    mode: str,
    num_appliances: int,
) -> str:
    """Generates a high-level natural language summary."""
    utilization = round((total_cost / budget) * 100, 1) if budget > 0 else 0
    mode_label = {"comfort": "Comfort", "savings": "Savings", "balanced": "Balanced"}[mode]

    if savings > 0:
        summary = (
            f"🎯 WattWise AI scheduled {num_appliances} appliance(s) consuming {total_units:.1f} kWh/month "
            f"at an estimated cost of ₹{total_cost:.0f}, utilizing {utilization}% of your ₹{budget:.0f} budget. "
            f"You save ₹{savings:.0f} this month! Running in {mode_label} mode."
        )
    else:
        summary = (
            f"⚡ WattWise AI scheduled {num_appliances} appliance(s) consuming {total_units:.1f} kWh/month "
            f"at ₹{total_cost:.0f} — slightly over budget by ₹{abs(savings):.0f}. "
            f"Consider switching to Savings mode or increasing your budget. Running in {mode_label} mode."
        )

    return summary


def _empty_schedule_response(budget: float, mode: str) -> Dict[str, Any]:
    """Returns an empty schedule response when no appliances exist."""
    return {
        "schedule": [],
        "total_daily_hours": 0.0,
        "total_monthly_units": 0.0,
        "total_monthly_cost": 0.0,
        "budget": budget,
        "budget_utilization_pct": 0.0,
        "savings": budget,
        "mode": mode,
        "summary": "No appliances added yet. Add appliances via an Amazon link to generate your schedule.",
        "trade_offs": ["Add at least one appliance to get started."],
    }
