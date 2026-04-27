"""
main.py — WattWise AI FastAPI Application Entry Point

Starts the FastAPI server with:
  - CORS middleware for React frontend communication
  - All API routers registered
  - Automatic SQLite DB initialization on startup
  - Interactive Swagger UI at /docs

Run with:
  uvicorn main:app --reload --port 8000
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv(".env")

# Local imports
from database import engine, Base
import models  # noqa: F401 — ensure models are imported so tables are created

from routers import appliances, preferences, scheduler

# ─────────────────────────────────────────────────────────────
#  LOGGING CONFIGURATION
# ─────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
#  LIFESPAN — DB INIT ON STARTUP
# ─────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create all database tables on application startup."""
    logger.info("🚀 WattWise AI starting up...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables initialized (SQLite: wattwise.db)")
    yield
    logger.info("🛑 WattWise AI shutting down.")


# ─────────────────────────────────────────────────────────────
#  APP INSTANCE
# ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="WattWise AI",
    description=(
        "⚡ Intelligent Appliance-Aware Energy Scheduling System.\n\n"
        "Add appliances via Amazon links, set your energy budget, and get a "
        "smart monthly usage schedule with full AI explainability."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ─────────────────────────────────────────────────────────────
#  CORS MIDDLEWARE
# ─────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all for local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────
#  ROUTERS
# ─────────────────────────────────────────────────────────────

app.include_router(appliances.router, prefix="/api")
app.include_router(preferences.router, prefix="/api")
app.include_router(scheduler.router, prefix="/api")


# ─────────────────────────────────────────────────────────────
#  HEALTH CHECK
# ─────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    """Health check endpoint — confirms API is running."""
    return {
        "status": "ok",
        "app": "WattWise AI",
        "version": "1.0.0",
        "message": "⚡ WattWise AI is running. Visit /docs for the interactive API.",
    }


@app.get("/health", tags=["Health"])
def health():
    """Detailed health check."""
    return {"status": "healthy", "database": "sqlite", "db_file": "wattwise.db"}
