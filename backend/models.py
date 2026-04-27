"""
models.py — SQLAlchemy ORM models for WattWise AI.
Defines Appliance, EnergySource, UserPreference, and ScheduleResult tables.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from sqlalchemy.sql import func
from database import Base


class Appliance(Base):
    """
    Represents an electrical appliance added by the user.
    Stores the product name, category, room assignment, quantity, and power consumption.
    """
    __tablename__ = "appliances"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)                   # Display name of the appliance
    category = Column(String(100), nullable=False)               # e.g., AC, Fan, Fridge
    room = Column(String(100), default="Unassigned")             # Bedroom, Hall, Kitchen, etc.
    quantity = Column(Integer, default=1, nullable=False)         # Number of this appliance
    power_watts = Column(Float, nullable=False)                  # Power consumption in Watts (per unit)
    source_url = Column(String(500), nullable=True)              # Original Amazon product URL
    source = Column(String(50), default="manual")                # 'scraped', 'estimated', 'manual'
    confidence = Column(Float, default=1.0)                      # Confidence score (0–1) of power value
    energy_rating = Column(String(20), nullable=True)            # Star rating if available
    brand = Column(String(100), nullable=True)                   # Brand name if extracted
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class UserPreference(Base):
    """
    Stores a user's energy preferences, budget settings, season, and energy source config.
    Each save creates a new record; the latest record is always used.
    """
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    monthly_budget = Column(Float, nullable=False)               # Budget in INR (₹)
    cost_per_unit = Column(Float, nullable=False)                # ₹ per kWh
    preferences_text = Column(Text, nullable=True)               # Free-text preferences
    mode = Column(String(20), default="balanced")                # 'comfort', 'savings', 'balanced'
    season = Column(String(20), default="summer")                # 'summer', 'winter', 'monsoon', 'autumn'

    # Energy sources as JSON: { solar_enabled, solar_capacity_kw, eb_enabled, battery_enabled, battery_capacity_kwh, power_cut }
    energy_sources = Column(JSON, nullable=True, default=lambda: {
        "solar_enabled": False,
        "solar_capacity_kw": 0,
        "eb_enabled": True,
        "battery_enabled": False,
        "battery_capacity_kwh": 0,
        "power_cut": False,
    })

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ScheduleResult(Base):
    """
    Stores generated schedule results for historical reference.
    """
    __tablename__ = "schedule_results"

    id = Column(Integer, primary_key=True, index=True)
    preference_id = Column(Integer, nullable=False)              # Which preferences were used
    total_units = Column(Float, nullable=False)                  # Total kWh consumed
    total_cost = Column(Float, nullable=False)                   # Total ₹ cost
    schedule_json = Column(Text, nullable=False)                 # Full schedule as JSON string
    explanation_json = Column(Text, nullable=False)              # AI explanations as JSON string
    created_at = Column(DateTime(timezone=True), server_default=func.now())
