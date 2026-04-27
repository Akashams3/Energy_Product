"""
services/ai_scheduler.py — LangGraph + Groq based AI Scheduling Engine

Enhanced with:
  - Energy source awareness (Solar, EB, Battery)
  - Season/weather impact on solar production
  - Room-based reasoning from user preferences
  - Quantity-aware scheduling (multiple units of same appliance)
  - Deterministic, preference-driven allocations (no random schedules)
"""

import os
import json
import logging
from typing import TypedDict, List, Dict, Any

from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

logger = logging.getLogger(__name__)

# Solar output multipliers by season
SOLAR_MULTIPLIERS = {
    "summer": 1.0,     # Peak solar production
    "autumn": 0.75,    # Reduced sunlight
    "winter": 0.60,    # Short days, low angle
    "monsoon": 0.40,   # Cloud cover reduces output
}


# State definition
class GraphState(TypedDict):
    appliances: List[Dict[str, Any]]
    monthly_budget: float
    cost_per_unit: float
    preferences_text: str
    mode: str
    season: str
    energy_sources: Dict[str, Any]

    # Internal state
    max_kwh: float
    solar_daily_kwh: float
    total_available_kwh: float

    # Outputs
    raw_llm_schedule: List[Dict[str, Any]]
    insights: List[str]
    energy_breakdown: Dict[str, float]
    final_schedule: List[Dict[str, Any]]
    total_monthly_cost: float
    total_monthly_units: float


# ─────────────────────────────────────────────────────────────
#  NODE 1: Prepare Data
# ─────────────────────────────────────────────────────────────

def prepare_data(state: GraphState) -> GraphState:
    """Calculates energy availability from all sources considering season."""
    monthly_budget = state.get("monthly_budget", 0)
    cost_per_unit = state.get("cost_per_unit", 1)
    season = state.get("season", "summer")
    energy_sources = state.get("energy_sources", {})

    # Power cut: EB becomes zero, battery cannot recharge
    power_cut = energy_sources.get("power_cut", False)
    if power_cut:
        energy_sources = {**energy_sources, "eb_enabled": False, "battery_enabled": False}

    # Budget-based kWh limit from EB
    max_kwh_from_budget = monthly_budget / cost_per_unit if cost_per_unit > 0 else 0

    # Solar calculation
    solar_enabled = energy_sources.get("solar_enabled", False)
    solar_capacity_kw = energy_sources.get("solar_capacity_kw", 0)
    solar_multiplier = SOLAR_MULTIPLIERS.get(season, 0.75)

    # Average 5 peak sun hours per day, adjusted by season
    solar_daily_kwh = solar_capacity_kw * 5 * solar_multiplier if solar_enabled else 0
    solar_monthly_kwh = solar_daily_kwh * 30

    # Battery disabled during power cut (cannot recharge without EB)
    battery_enabled = energy_sources.get("battery_enabled", False)
    battery_capacity_kwh = energy_sources.get("battery_capacity_kwh", 0) if battery_enabled else 0

    # EB is zero during power cut
    eb_enabled = energy_sources.get("eb_enabled", True)
    eb_monthly_kwh = max_kwh_from_budget if eb_enabled else 0

    total_available_kwh = solar_monthly_kwh + eb_monthly_kwh + (battery_capacity_kwh * 30)

    logger.info(
        f"Energy calc: Solar={solar_monthly_kwh:.1f}kWh/mo, EB={eb_monthly_kwh:.1f}kWh/mo, "
        f"Battery={battery_capacity_kwh:.1f}kWh/day, Season={season} ({solar_multiplier*100:.0f}%)"
    )

    return {
        "max_kwh": max_kwh_from_budget,
        "solar_daily_kwh": solar_daily_kwh,
        "total_available_kwh": total_available_kwh,
    }


# ─────────────────────────────────────────────────────────────
#  NODE 2: LLM Schedule Generation
# ─────────────────────────────────────────────────────────────

def generate_llm_schedule(state: GraphState) -> GraphState:
    """Calls Groq LLM to intelligently allocate hours based on structured inputs."""
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set. Cannot use AI scheduler.")

        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            groq_api_key=api_key,
            model_kwargs={"response_format": {"type": "json_object"}}
        )

        energy_sources = state.get("energy_sources", {})
        season = state.get("season", "summer")
        solar_multiplier = SOLAR_MULTIPLIERS.get(season, 0.75)
        power_cut = energy_sources.get("power_cut", False)

        # During power cut, override EB and battery off
        if power_cut:
            energy_sources = {**energy_sources, "eb_enabled": False, "battery_enabled": False}

        energy_context = []
        if energy_sources.get("solar_enabled"):
            energy_context.append(
                f"- SOLAR: {energy_sources['solar_capacity_kw']}kW panels, "
                f"producing ~{state['solar_daily_kwh']:.1f} kWh/day "
                f"(Season: {season.title()}, efficiency: {solar_multiplier*100:.0f}%). "
                f"Solar is available roughly 6 AM to 6 PM."
            )
        if energy_sources.get("eb_enabled", True):
            energy_context.append(
                f"- EB (Grid): Available 24/7. Budget allows up to {state['max_kwh']:.1f} kWh/month."
            )
        if energy_sources.get("battery_enabled"):
            energy_context.append(
                f"- BATTERY: {energy_sources['battery_capacity_kwh']} kWh capacity. "
                f"Can store excess solar for evening/night use."
            )

        energy_str = "\n".join(energy_context) if energy_context else "- EB (Grid) only, 24/7 available."

        power_cut_notice = ""
        if power_cut:
            power_cut_notice = """
## ⚠ POWER CUT MODE ACTIVE
The EB (grid) is completely unavailable. Battery cannot recharge (no EB to charge from).
ONLY solar energy is available, and ONLY during daylight hours (6 AM – 6 PM).
- All appliances that require EB must have their hours drastically reduced or set to 0.
- Only run essential appliances during solar hours.
- Appliances like fridge, router may run at reduced capacity on solar only.
- High-power appliances (AC, washing machine, water heater) should be minimized or avoided.
- Clearly explain in each item's explanation that this is due to power cut.
"""

        system_prompt = f"""You are WattWise AI, an expert energy utilization scheduler for Indian households.

## YOUR TASK
Given appliances, energy sources, season, and user preferences, generate a PRECISE daily usage schedule.

## ENERGY SOURCES AVAILABLE
{energy_str}
{power_cut_notice}

## KEY RULES
1. **Preference-Driven**: The user's text preferences are THE MOST IMPORTANT input. Parse them carefully.
   - If user says "I stay in hall in morning", schedule hall appliances (lights, fans) during morning hours.
   - If user says "use AC at night in bedroom", schedule bedroom AC for night hours.
   - Match appliance ROOM to the user's location preferences.

2. **Quantity Awareness**: If an appliance has quantity > 1, allocate hours for EACH unit.
   The monthly_units should be: power_watts/1000 * daily_hours * 30 * quantity.

3. **Energy Source Assignment**: 
   - Assign SOLAR to daytime appliances (6 AM – 6 PM) when solar is enabled.
   - Assign BATTERY to evening appliances (6 PM – 10 PM) when battery is enabled.
   - Assign EB to nighttime and high-power appliances.
   - Stay within each source's capacity limits.

4. **Season Awareness**: Current season is {season.upper()}.
   - Summer: More AC usage needed, more solar available
   - Winter: Less AC, more heater, less solar
   - Monsoon: Minimal solar, more indoor time
   - Autumn: Moderate everything

5. **Realistic Hours**: 
   - Fridge = 24h (always on)
   - Router = 24h (always on)
   - AC = 4-10h depending on season
   - Fan = 6-16h depending on season
   - Lights = 6-10h
   - Washing Machine = 1-2h
   - TV = 2-6h

6. **Budget Constraint**: Total monthly cost from EB must not exceed the budget.
   Solar energy has NO cost. Battery stores solar (free).
   Only EB consumption costs money at ₹{state['cost_per_unit']}/kWh.

7. **NO RANDOM SCHEDULES**: Every time slot must be justified by the user's preferences or standard usage patterns.

## OUTPUT FORMAT (strict JSON)
{{
    "schedule": [
        {{
            "appliance_id": <int>,
            "appliance_name": "<string>",
            "allocated_daily_hours": <float>,
            "time_slots": ["<time range string>"],
            "energy_source": "Solar" | "EB" | "Battery" | "Mixed",
            "explanation": "<why this allocation and timing>",
            "why_not_more": "<constraint explanation>"
        }}
    ],
    "energy_breakdown": {{
        "solar_kwh": <float>,
        "eb_kwh": <float>,
        "battery_kwh": <float>
    }},
    "insights": ["<string>"]
}}
"""

        user_message = f"""
## Appliances (with rooms and quantities)
{json.dumps(state['appliances'], indent=2)}

## User Preferences (CRITICAL - honor these precisely)
"{state['preferences_text']}"

## Budget: ₹{state['monthly_budget']}/month at ₹{state['cost_per_unit']}/kWh
## Mode: {state['mode']} ({'maximize comfort' if state['mode'] == 'comfort' else 'maximize savings' if state['mode'] == 'savings' else 'balance comfort and savings'})
## Season: {season.title()}
## Max Monthly kWh from EB: {state['max_kwh']:.1f}
## Solar Daily Production: {state['solar_daily_kwh']:.1f} kWh/day

Generate the optimal schedule. Remember: USER PREFERENCES ARE SACRED. Do not ignore room or time preferences.
"""

        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ])

        response_json = json.loads(response.content)

        return {
            "raw_llm_schedule": response_json.get("schedule", []),
            "insights": response_json.get("insights", []),
            "energy_breakdown": response_json.get("energy_breakdown", {})
        }

    except Exception as e:
        logger.error(f"Error during LLM generation: {e}")
        return {
            "raw_llm_schedule": [],
            "insights": [f"AI Scheduling failed: {str(e)}. Retrying with fallback engine."],
            "energy_breakdown": {}
        }


# ─────────────────────────────────────────────────────────────
#  NODE 3: Validate & Calculate Math
# ─────────────────────────────────────────────────────────────

def validate_and_calculate_math(state: GraphState) -> GraphState:
    """Takes the LLM's suggested hours, calculates actual kWh and Costs."""

    raw_schedule = state.get("raw_llm_schedule", [])
    appliances = state.get("appliances", [])

    # Create lookup map
    app_map = {app["id"]: app for app in appliances}

    final_schedule = []
    total_units = 0.0
    total_cost = 0.0
    cost_per_unit = state["cost_per_unit"]

    solar_kwh_total = 0.0
    eb_kwh_total = 0.0
    battery_kwh_total = 0.0

    for item in raw_schedule:
        app_id = item.get("appliance_id")
        app_data = app_map.get(app_id)

        if not app_data:
            continue

        daily_hours = float(item.get("allocated_daily_hours", 0))
        quantity = app_data.get("quantity", 1)
        power_kw = app_data["power_watts"] / 1000.0

        # Calculate with quantity
        monthly_units = round(power_kw * daily_hours * 30 * quantity, 2)
        energy_source = item.get("energy_source", "EB")

        # Calculate cost based on energy source
        if energy_source == "Solar":
            monthly_cost = 0.0
            solar_kwh_total += monthly_units
        elif energy_source == "Battery":
            monthly_cost = 0.0
            battery_kwh_total += monthly_units
        elif energy_source == "Mixed":
            # Assume 50% solar, 50% EB for mixed
            monthly_cost = round((monthly_units * 0.5) * cost_per_unit, 2)
            solar_kwh_total += monthly_units * 0.5
            eb_kwh_total += monthly_units * 0.5
        else:
            monthly_cost = round(monthly_units * cost_per_unit, 2)
            eb_kwh_total += monthly_units

        total_units += monthly_units
        total_cost += monthly_cost

        final_schedule.append({
            "appliance_id": app_data["id"],
            "appliance_name": app_data["name"],
            "category": app_data["category"],
            "room": app_data.get("room", "Unassigned"),
            "quantity": quantity,
            "power_watts": app_data["power_watts"],
            "daily_hours": daily_hours,
            "time_slots": item.get("time_slots", ["Flexible"]),
            "monthly_units": monthly_units,
            "monthly_cost": monthly_cost,
            "explanation": item.get("explanation", "AI suggested allocation."),
            "why_not_more": item.get("why_not_more", "Standard limits applied."),
            "energy_source": energy_source,
        })

    # Calculate energy breakdown percentages
    energy_breakdown = {
        "solar_kwh": round(solar_kwh_total, 2),
        "eb_kwh": round(eb_kwh_total, 2),
        "battery_kwh": round(battery_kwh_total, 2),
        "solar_percentage": round((solar_kwh_total / total_units * 100) if total_units > 0 else 0, 1),
        "eb_percentage": round((eb_kwh_total / total_units * 100) if total_units > 0 else 0, 1),
        "battery_percentage": round((battery_kwh_total / total_units * 100) if total_units > 0 else 0, 1),
    }

    return {
        "final_schedule": final_schedule,
        "total_monthly_units": round(total_units, 2),
        "total_monthly_cost": round(total_cost, 2),
        "energy_breakdown": energy_breakdown,
    }


# ─────────────────────────────────────────────────────────────
#  BUILD LANGGRAPH WORKFLOW
# ─────────────────────────────────────────────────────────────

workflow = StateGraph(GraphState)

workflow.add_node("prepare", prepare_data)
workflow.add_node("llm", generate_llm_schedule)
workflow.add_node("calculate", validate_and_calculate_math)

workflow.add_edge("prepare", "llm")
workflow.add_edge("llm", "calculate")
workflow.add_edge("calculate", END)

workflow.set_entry_point("prepare")

ai_scheduler_app = workflow.compile()


def compute_schedule_ai(
    appliances: List[Dict[str, Any]],
    monthly_budget: float,
    cost_per_unit: float,
    preferences_text: str = "",
    mode: str = "balanced",
    season: str = "summer",
    energy_sources: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """Entry point for the AI scheduler to be called by routes."""

    if energy_sources is None:
        energy_sources = {"solar_enabled": False, "eb_enabled": True, "battery_enabled": False, "power_cut": False}

    power_cut = energy_sources.get("power_cut", False)

    # If no Groq API Key, fallback to original logic for safety
    if not os.getenv("GROQ_API_KEY") or os.getenv("GROQ_API_KEY") == "dummy":
        logger.warning("No GROQ_API_KEY detected. Aborting AI generation.")
        from services.optimizer import compute_schedule
        result = compute_schedule(appliances, monthly_budget, cost_per_unit, preferences_text, mode)
        result["season"] = season
        result["energy_breakdown"] = None
        return result

    initial_state = {
        "appliances": appliances,
        "monthly_budget": monthly_budget,
        "cost_per_unit": cost_per_unit,
        "preferences_text": preferences_text,
        "mode": mode,
        "season": season,
        "energy_sources": energy_sources,
    }

    result = ai_scheduler_app.invoke(initial_state)

    total_cost = result.get("total_monthly_cost", 0)
    savings = round(monthly_budget - total_cost, 2)
    utilization_pct = round((total_cost / monthly_budget) * 100, 1) if monthly_budget > 0 else 0

    return {
        "schedule": result.get("final_schedule", []),
        "total_daily_hours": round(sum(i["daily_hours"] for i in result.get("final_schedule", [])), 1),
        "total_monthly_units": result.get("total_monthly_units", 0),
        "total_monthly_cost": total_cost,
        "budget": monthly_budget,
        "budget_utilization_pct": utilization_pct,
        "savings": savings,
        "mode": mode,
        "season": season,
        "summary": f"{'⚠ POWER CUT MODE: EB unavailable, battery cannot recharge. ' if power_cut else ''}AI-powered schedule generated for {season.title()} season using LangGraph. "
                   f"Energy sources: {', '.join(k.replace('_enabled','').title() for k,v in energy_sources.items() if v and 'enabled' in k)}.",
        "trade_offs": result.get("insights", []),
        "energy_breakdown": result.get("energy_breakdown"),
        "power_cut": power_cut,
    }
