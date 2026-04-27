"""
routers/appliances.py — Appliance management endpoints for WattWise AI.

Endpoints:
  POST   /appliances/link         — Add appliance via Amazon URL
  POST   /appliances/manual       — Add appliance manually
  POST   /appliances/bulk         — Add multiple appliances at once
  GET    /appliances               — List all appliances
  GET    /appliances/{id}         — Get single appliance
  PATCH  /appliances/{id}         — Update appliance details
  DELETE /appliances/{id}         — Remove an appliance
  DELETE /appliances               — Remove all appliances
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

import models
import schemas
from database import get_db
from services.scraper import scrape_amazon_product
from services.fallback_db import detect_category, estimate_watts_from_text

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/appliances", tags=["Appliances"])


# ─────────────────────────────────────────────────────────────
#  ADD APPLIANCE VIA AMAZON LINK
# ─────────────────────────────────────────────────────────────

@router.post("/link", response_model=schemas.ApplianceResponse, status_code=status.HTTP_201_CREATED)
def add_appliance_via_link(body: schemas.ApplianceLinkRequest, db: Session = Depends(get_db)):
    """
    Accepts an Amazon product URL, scrapes it for appliance data,
    applies fallback estimation if needed, and stores the appliance.
    Now accepts category from user to improve accuracy.
    """
    url = body.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL must not be empty.")

    # Basic URL validation
    if "amazon" not in url.lower() and "amzn" not in url.lower():
        logger.warning(f"Non-Amazon URL received: {url}")

    logger.info(f"Starting scrape for: {url} (user category: {body.category})")

    # ── Scrape with 3-tier fallback ──────────────────────────
    scraped = scrape_amazon_product(url, user_category=body.category)

    if scraped["success"]:
        appliance = models.Appliance(
            name=scraped["name"],
            category=body.category or scraped["category"],  # Prefer user category
            room=body.room or "Unassigned",
            quantity=body.quantity,
            power_watts=scraped["power_watts"],
            source_url=url,
            source=scraped["source"],
            confidence=scraped["confidence"],
            energy_rating=scraped.get("energy_rating"),
            brand=scraped.get("brand"),
        )
    else:
        # Final fallback — estimate from URL text
        logger.warning(f"All scraping tiers failed: {scraped['error']}. Using basic estimation.")
        url_text = url.replace("-", " ").replace("/", " ").replace("_", " ")
        category = body.category or detect_category(url_text) or "Other"
        watts, confidence, method = estimate_watts_from_text(url_text, category)

        appliance = models.Appliance(
            name=f"(Estimated) {category}",
            category=category,
            room=body.room or "Unassigned",
            quantity=body.quantity,
            power_watts=watts,
            source_url=url,
            source="estimated",
            confidence=confidence,
        )

    db.add(appliance)
    db.commit()
    db.refresh(appliance)

    logger.info(f"Appliance saved: {appliance.name} — {appliance.power_watts}W x{appliance.quantity} [{appliance.source}]")
    return appliance


# ─────────────────────────────────────────────────────────────
#  ADD APPLIANCE MANUALLY
# ─────────────────────────────────────────────────────────────

@router.post("/manual", response_model=schemas.ApplianceResponse, status_code=status.HTTP_201_CREATED)
def add_appliance_manually(body: schemas.ApplianceManualRequest, db: Session = Depends(get_db)):
    """Adds an appliance with user-provided data (no scraping required)."""
    if body.power_watts <= 0:
        raise HTTPException(status_code=400, detail="Power must be greater than 0 watts.")

    appliance = models.Appliance(
        name=body.name,
        category=body.category,
        room=body.room or "Unassigned",
        quantity=body.quantity,
        power_watts=body.power_watts,
        source="manual",
        confidence=1.0,
        brand=body.brand,
    )
    db.add(appliance)
    db.commit()
    db.refresh(appliance)
    return appliance


# ─────────────────────────────────────────────────────────────
#  BULK ADD APPLIANCES
# ─────────────────────────────────────────────────────────────

@router.post("/bulk", response_model=List[schemas.ApplianceResponse], status_code=status.HTTP_201_CREATED)
def add_appliances_bulk(body: schemas.ApplianceBulkRequest, db: Session = Depends(get_db)):
    """
    Adds multiple appliances in a single request.
    Each item can have a URL (scraped) or manual power_watts.
    """
    results = []

    for item in body.appliances:
        if item.url and item.url.strip():
            # Scrape from URL
            scraped = scrape_amazon_product(item.url.strip(), user_category=item.category)
            if scraped["success"]:
                appliance = models.Appliance(
                    name=scraped["name"],
                    category=item.category or scraped["category"],
                    room=item.room or "Unassigned",
                    quantity=item.quantity,
                    power_watts=scraped["power_watts"],
                    source_url=item.url,
                    source=scraped["source"],
                    confidence=scraped["confidence"],
                    energy_rating=scraped.get("energy_rating"),
                    brand=scraped.get("brand") or item.brand,
                )
            else:
                # Fallback estimation
                watts, conf, _ = estimate_watts_from_text("", item.category)
                appliance = models.Appliance(
                    name=f"(Estimated) {item.category}",
                    category=item.category,
                    room=item.room or "Unassigned",
                    quantity=item.quantity,
                    power_watts=watts,
                    source_url=item.url,
                    source="estimated",
                    confidence=conf,
                )
        elif item.power_watts and item.power_watts > 0:
            # Manual entry
            appliance = models.Appliance(
                name=item.name or item.category,
                category=item.category,
                room=item.room or "Unassigned",
                quantity=item.quantity,
                power_watts=item.power_watts,
                source="manual",
                confidence=1.0,
                brand=item.brand,
            )
        else:
            # Category-only estimation
            watts, conf, _ = estimate_watts_from_text("", item.category)
            appliance = models.Appliance(
                name=f"{item.category}",
                category=item.category,
                room=item.room or "Unassigned",
                quantity=item.quantity,
                power_watts=watts,
                source="estimated",
                confidence=conf,
            )

        db.add(appliance)
        db.flush()  # Get ID without committing
        results.append(appliance)

    db.commit()
    for a in results:
        db.refresh(a)

    logger.info(f"Bulk added {len(results)} appliances")
    return results


# ─────────────────────────────────────────────────────────────
#  LIST ALL APPLIANCES
# ─────────────────────────────────────────────────────────────

@router.get("", response_model=List[schemas.ApplianceResponse])
def list_appliances(db: Session = Depends(get_db)):
    """Returns all stored appliances, newest first."""
    return db.query(models.Appliance).order_by(models.Appliance.created_at.desc()).all()


# ─────────────────────────────────────────────────────────────
#  GET SINGLE APPLIANCE
# ─────────────────────────────────────────────────────────────

@router.get("/{appliance_id}", response_model=schemas.ApplianceResponse)
def get_appliance(appliance_id: int, db: Session = Depends(get_db)):
    """Returns details of a single appliance by ID."""
    appliance = db.query(models.Appliance).filter(models.Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail=f"Appliance {appliance_id} not found.")
    return appliance


# ─────────────────────────────────────────────────────────────
#  UPDATE APPLIANCE
# ─────────────────────────────────────────────────────────────

@router.patch("/{appliance_id}", response_model=schemas.ApplianceResponse)
def update_appliance(
    appliance_id: int,
    body: schemas.ApplianceUpdateRequest,
    db: Session = Depends(get_db),
):
    """Partially updates an appliance's fields (name, room, power, category, brand, quantity)."""
    appliance = db.query(models.Appliance).filter(models.Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail=f"Appliance {appliance_id} not found.")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(appliance, field, value)

    # If power was manually updated, mark as manual and reset confidence
    if "power_watts" in update_data:
        appliance.source = "manual"
        appliance.confidence = 1.0

    db.commit()
    db.refresh(appliance)
    return appliance


# ─────────────────────────────────────────────────────────────
#  DELETE APPLIANCE
# ─────────────────────────────────────────────────────────────

@router.delete("/{appliance_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appliance(appliance_id: int, db: Session = Depends(get_db)):
    """Permanently removes an appliance from the database."""
    appliance = db.query(models.Appliance).filter(models.Appliance.id == appliance_id).first()
    if not appliance:
        raise HTTPException(status_code=404, detail=f"Appliance {appliance_id} not found.")

    db.delete(appliance)
    db.commit()
    return None


# ─────────────────────────────────────────────────────────────
#  DELETE ALL APPLIANCES
# ─────────────────────────────────────────────────────────────

@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_all_appliances(db: Session = Depends(get_db)):
    """Removes all appliances from the database."""
    db.query(models.Appliance).delete()
    db.commit()
    return None
