"""
schemas.py — Pydantic schemas for WattWise AI request/response validation.
Defines all input/output data shapes for the API.
"""

from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict
from datetime import datetime


# ─────────────────────────────────────────────────────────────
#  ENERGY SOURCE SCHEMAS
# ─────────────────────────────────────────────────────────────

class EnergySourceConfig(BaseModel):
    """Configuration for available energy sources."""
    solar_enabled: bool = False
    solar_capacity_kw: float = 0.0          # Solar panel capacity in kW
    eb_enabled: bool = True                  # Electricity Board (grid)
    battery_enabled: bool = False
    battery_capacity_kwh: float = 0.0        # Battery storage in kWh
    power_cut: bool = False                  # Power cut mode: EB=0, battery cannot recharge


# ─────────────────────────────────────────────────────────────
#  APPLIANCE SCHEMAS
# ─────────────────────────────────────────────────────────────

class ApplianceLinkRequest(BaseModel):
    """Request body for adding an appliance via Amazon URL."""
    url: str                                    # Amazon product URL
    category: Optional[str] = None              # User-specified category (overrides auto-detection)
    room: Optional[str] = "Unassigned"          # Room assignment
    quantity: int = 1                            # Number of this appliance

    @field_validator("quantity")
    @classmethod
    def qty_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("Quantity must be at least 1")
        return v


class ApplianceManualRequest(BaseModel):
    """Request body for manually adding an appliance (without URL)."""
    name: str
    category: str
    room: Optional[str] = "Unassigned"
    power_watts: float
    quantity: int = 1
    brand: Optional[str] = None

    @field_validator("quantity")
    @classmethod
    def qty_must_be_positive(cls, v):
        if v < 1:
            raise ValueError("Quantity must be at least 1")
        return v


class ApplianceBulkItem(BaseModel):
    """A single item in a bulk add request."""
    url: Optional[str] = None                   # Amazon URL (if adding via link)
    name: Optional[str] = None                  # Manual name (if no URL)
    category: str                               # Required category
    room: str = "Unassigned"
    quantity: int = 1
    power_watts: Optional[float] = None         # Manual power (if no URL)
    brand: Optional[str] = None


class ApplianceBulkRequest(BaseModel):
    """Request body for adding multiple appliances at once."""
    appliances: List[ApplianceBulkItem]


class ApplianceUpdateRequest(BaseModel):
    """Request body for updating an existing appliance."""
    name: Optional[str] = None
    category: Optional[str] = None
    room: Optional[str] = None
    power_watts: Optional[float] = None
    quantity: Optional[int] = None
    brand: Optional[str] = None


class ApplianceResponse(BaseModel):
    """Response schema for a single appliance."""
    id: int
    name: str
    category: str
    room: str
    quantity: int
    power_watts: float
    source_url: Optional[str] = None
    source: str
    confidence: float
    energy_rating: Optional[str] = None
    brand: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────
#  USER PREFERENCE SCHEMAS
# ─────────────────────────────────────────────────────────────

class PreferenceRequest(BaseModel):
    """Request body for setting user budget, season, energy sources, and preferences."""
    monthly_budget: float                       # Monthly budget in ₹
    cost_per_unit: float = 7.5                  # ₹ per kWh (e.g., 7.5)
    preferences_text: Optional[str] = ""       # e.g., "I stay in hall in morning, use AC at night"
    mode: Optional[str] = "balanced"           # 'comfort', 'savings', 'balanced'
    season: Optional[str] = "summer"           # 'summer', 'winter', 'monsoon', 'autumn'
    energy_sources: Optional[EnergySourceConfig] = None

    @field_validator("monthly_budget")
    @classmethod
    def budget_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Monthly budget must be greater than 0")
        return v

    @field_validator("cost_per_unit")
    @classmethod
    def cost_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("Cost per unit must be greater than 0")
        return v


class PreferenceResponse(BaseModel):
    """Response schema for user preferences."""
    id: int
    monthly_budget: float
    cost_per_unit: float
    preferences_text: Optional[str] = ""
    mode: str
    season: str
    energy_sources: Optional[dict] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────────
#  SCHEDULING SCHEMAS
# ─────────────────────────────────────────────────────────────

class ScheduleRequest(BaseModel):
    """
    Request body for generating an optimized schedule.
    Optionally override the stored preferences with inline values.
    """
    monthly_budget: Optional[float] = None      # Override stored budget
    cost_per_unit: Optional[float] = None       # Override stored cost
    preferences_text: Optional[str] = None     # Override stored text prefs
    mode: Optional[str] = None                 # Override stored mode
    season: Optional[str] = None               # Override stored season
    energy_sources: Optional[EnergySourceConfig] = None


class EnergySourceBreakdown(BaseModel):
    """Breakdown of energy consumed from each source."""
    solar_kwh: float = 0.0
    eb_kwh: float = 0.0
    battery_kwh: float = 0.0
    solar_percentage: float = 0.0
    eb_percentage: float = 0.0
    battery_percentage: float = 0.0


class ApplianceScheduleItem(BaseModel):
    """Schedule entry for a single appliance."""
    appliance_id: int
    appliance_name: str
    category: str
    room: str
    quantity: int
    power_watts: float
    daily_hours: float                          # Recommended hours per day
    time_slots: List[str]                       # e.g., ["7 PM – 9 PM"]
    monthly_units: float                        # kWh consumed per month
    monthly_cost: float                         # ₹ cost per month
    explanation: str                            # Why this allocation
    why_not_more: str                           # Why it can't get more hours
    energy_source: Optional[str] = "EB"        # Primary energy source for this appliance


class ScheduleResponse(BaseModel):
    """Complete schedule response with summary and explanations."""
    schedule: List[ApplianceScheduleItem]
    total_daily_hours: float
    total_monthly_units: float
    total_monthly_cost: float
    budget: float
    budget_utilization_pct: float               # % of budget used
    savings: float                              # ₹ remaining
    mode: str
    season: str
    summary: str                                # High-level AI summary
    trade_offs: List[str]                       # List of trade-off statements
    energy_breakdown: Optional[EnergySourceBreakdown] = None
    power_cut: bool = False                     # Whether power cut mode was active


# ─────────────────────────────────────────────────────────────
#  SCRAPER / INGESTION SCHEMAS
# ─────────────────────────────────────────────────────────────

class ScrapedApplianceData(BaseModel):
    """Internal schema for data returned by the scraper service."""
    name: str
    category: str
    brand: Optional[str] = None
    power_watts: Optional[float] = None
    energy_rating: Optional[str] = None
    source: str = "scraped"                     # 'scraped', 'estimated'
    confidence: float = 1.0
    raw_title: Optional[str] = None
    raw_description: Optional[str] = None
