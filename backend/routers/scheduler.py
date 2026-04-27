"""
routers/scheduler.py — Smart scheduling endpoints for WattWise AI.

Endpoints:
  POST  /generate-schedule    — Generate an optimized appliance usage schedule
  GET   /schedule/history     — Get past schedule results
  GET   /schedule/{id}        — Get a specific past schedule
"""

import json
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from services.ai_scheduler import compute_schedule_ai

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Scheduler"])


@router.post("/generate-schedule", response_model=schemas.ScheduleResponse)
def generate_schedule(
    body: Optional[schemas.ScheduleRequest] = None,
    db: Session = Depends(get_db),
):
    """
    Generates an optimized energy usage schedule.

    Uses the stored latest preferences unless overrides are provided in the request body.
    Now includes energy source configuration and season for solar calculations.
    Returns per-appliance schedule with energy source breakdown.
    """
    # ── Fetch all appliances ─────────────────────────────────
    appliances = db.query(models.Appliance).all()
    appliance_dicts = [
        {
            "id": a.id,
            "name": a.name,
            "category": a.category,
            "room": a.room,
            "quantity": a.quantity,
            "power_watts": a.power_watts,
        }
        for a in appliances
    ]

    # ── Get preferences — stored or overridden ────────────────
    pref = (
        db.query(models.UserPreference)
        .order_by(models.UserPreference.created_at.desc())
        .first()
    )

    if not pref and (body is None or body.monthly_budget is None):
        raise HTTPException(
            status_code=422,
            detail="No preferences found. Please set your budget via POST /preferences first, "
                   "or pass monthly_budget and cost_per_unit in the request body.",
        )

    # Apply overrides from request body if provided
    monthly_budget = (body.monthly_budget if body and body.monthly_budget is not None
                      else pref.monthly_budget)
    cost_per_unit = (body.cost_per_unit if body and body.cost_per_unit is not None
                     else pref.cost_per_unit)
    preferences_text = (body.preferences_text if body and body.preferences_text is not None
                        else (pref.preferences_text if pref else ""))
    mode = (body.mode if body and body.mode is not None
            else (pref.mode if pref else "balanced"))
    season = (body.season if body and body.season is not None
              else (pref.season if pref else "summer"))

    # Energy sources
    if body and body.energy_sources is not None:
        energy_sources = body.energy_sources.model_dump()
    elif pref and pref.energy_sources:
        energy_sources = pref.energy_sources
    else:
        energy_sources = {"solar_enabled": False, "eb_enabled": True, "battery_enabled": False}

    # ── Run AI optimizer ─────────────────────────────────────
    logger.info(
        f"Generating schedule: budget=₹{monthly_budget}, mode={mode}, season={season}, "
        f"appliances={len(appliance_dicts)}, energy_sources={energy_sources}"
    )

    result = compute_schedule_ai(
        appliances=appliance_dicts,
        monthly_budget=monthly_budget,
        cost_per_unit=cost_per_unit,
        preferences_text=preferences_text,
        mode=mode,
        season=season,
        energy_sources=energy_sources,
    )

    # ── Persist schedule result ──────────────────────────────
    if pref:
        schedule_record = models.ScheduleResult(
            preference_id=pref.id,
            total_units=result["total_monthly_units"],
            total_cost=result["total_monthly_cost"],
            schedule_json=json.dumps(result["schedule"]),
            explanation_json=json.dumps(result["trade_offs"]),
        )
        db.add(schedule_record)
        db.commit()

    return result


@router.get("/schedule/history")
def get_schedule_history(
    limit: int = Query(default=10, le=50),
    db: Session = Depends(get_db),
):
    """Returns past schedule generation results, newest first."""
    records = (
        db.query(models.ScheduleResult)
        .order_by(models.ScheduleResult.created_at.desc())
        .limit(limit)
        .all()
    )

    history = []
    for r in records:
        history.append({
            "id": r.id,
            "preference_id": r.preference_id,
            "total_units": r.total_units,
            "total_cost": r.total_cost,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })

    return {"history": history, "count": len(history)}


@router.get("/schedule/history/{schedule_id}")
def get_schedule_by_id(schedule_id: int, db: Session = Depends(get_db)):
    """Returns the full details of a specific past schedule."""
    record = db.query(models.ScheduleResult).filter(models.ScheduleResult.id == schedule_id).first()
    if not record:
        raise HTTPException(status_code=404, detail=f"Schedule {schedule_id} not found.")

    return {
        "id": record.id,
        "preference_id": record.preference_id,
        "total_units": record.total_units,
        "total_cost": record.total_cost,
        "schedule": json.loads(record.schedule_json),
        "trade_offs": json.loads(record.explanation_json),
        "created_at": record.created_at.isoformat() if record.created_at else None,
    }
