"""Main FastAPI application entry point.

ZRAOS: Zone Readiness & Action Orchestration System

System Architecture:
  - Event-sourced (all state changes are events)
  - Snapshot-assisted (immutable readiness snapshots)
  - AI-augmented (predictions inform recommendations)
  - Human-in-the-loop (approval required for critical actions)

Modules (A-I):
  A. Occupancy Intelligence
  B. Machine Readiness Intelligence
  C. Human Availability Intelligence
  D. Planning & Intent Layer
  E. Zone Readiness Snapshot Engine
  F. AI Prediction Layer
  G. Action Recommendation Engine
  H. Human-in-the-Loop Approval
  I. Action Execution & Audit

All data flows from ERD tables via repositories.
No invented state, no hidden logic.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config import config
from api.routes import router
from utils.logger import setup_logger

logger = setup_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle management.
    
    Startup: Initialize database connections, load models
    Shutdown: Gracefully close connections
    """
    # Startup
    logger.info(
        f"Starting ZRAOS on {config.api.host}:{config.api.port}"
    )
    logger.info(f"Database: {config.database.host}:{config.database.port}")
    logger.info(f"AI Model: {config.ai_model.model_version}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down ZRAOS")


app = FastAPI(
    title="ZRAOS - Zone Readiness & Action Orchestration System",
    description="Event-sourced system for real-time zone readiness assessment and safe action orchestration.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(router, tags=["ZRAOS"])


@app.get("/")
def root():
    """Root endpoint - system information."""
    return {
        "system": "ZRAOS",
        "version": "1.0.0",
        "description": "Zone Readiness & Action Orchestration System",
        "status": "online",
        "modules": [
            "A: Occupancy Intelligence",
            "B: Machine Readiness Intelligence",
            "C: Human Availability Intelligence",
            "D: Planning & Intent Layer",
            "E: Zone Readiness Snapshot Engine",
            "F: AI Prediction Layer",
            "G: Action Recommendation Engine",
            "H: Human-in-the-Loop Approval",
            "I: Action Execution & Audit"
        ],
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host=config.api.host,
        port=config.api.port,
        workers=config.api.workers if not config.api.debug else 1,
        reload=config.api.debug
    )
