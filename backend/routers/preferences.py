"""
routers/preferences.py — User preferences and budget management endpoints.

Endpoints:
  POST  /preferences         — Save/update user budget, season, energy sources, and preferences
  GET   /preferences/latest  — Get most recent preferences
  GET   /preferences          — Get all saved preference sets
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/preferences", tags=["Preferences"])


@router.post("", response_model=schemas.PreferenceResponse, status_code=201)
def set_preferences(body: schemas.PreferenceRequest, db: Session = Depends(get_db)):
    """
    Saves user's budget, energy preferences, season, and energy source configuration.
    Each call creates a new record; the latest is used for scheduling.
    """
    valid_modes = {"comfort", "savings", "balanced"}
    mode = body.mode if body.mode in valid_modes else "balanced"

    valid_seasons = {"summer", "winter", "monsoon", "autumn"}
    season = body.season if body.season in valid_seasons else "summer"

    # Build energy sources dict
    energy_sources = None
    if body.energy_sources:
        energy_sources = body.energy_sources.model_dump()
    else:
        energy_sources = {
            "solar_enabled": False,
            "solar_capacity_kw": 0,
            "eb_enabled": True,
            "battery_enabled": False,
            "battery_capacity_kwh": 0,
        }

    pref = models.UserPreference(
        monthly_budget=body.monthly_budget,
        cost_per_unit=body.cost_per_unit,
        preferences_text=body.preferences_text or "",
        mode=mode,
        season=season,
        energy_sources=energy_sources,
    )

    db.add(pref)
    db.commit()
    db.refresh(pref)

    logger.info(f"Preferences saved — budget: ₹{body.monthly_budget}, mode: {mode}, season: {season}")
    return pref


@router.get("/latest", response_model=schemas.PreferenceResponse)
def get_latest_preferences(db: Session = Depends(get_db)):
    """Returns the most recently saved user preferences."""
    pref = (
        db.query(models.UserPreference)
        .order_by(models.UserPreference.created_at.desc())
        .first()
    )
    if not pref:
        raise HTTPException(
            status_code=404,
            detail="No preferences found. Please set your budget and preferences first.",
        )
    return pref


@router.get("", response_model=List[schemas.PreferenceResponse])
def list_preferences(db: Session = Depends(get_db)):
    """Returns all saved preference sets, newest first."""
    return (
        db.query(models.UserPreference)
        .order_by(models.UserPreference.created_at.desc())
        .all()
    )
