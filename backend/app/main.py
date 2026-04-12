"""
FastAPI main application — FD PrediX: AI-Powered Claims Intelligence
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Load environment variables from .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

from app.api import upload, split, train, evaluate, predict, simulator, claims
from app.database import init_db, reset_demo, save_claim

# Initialize FastAPI app
app = FastAPI(
    title="FD PrediX — AI-Powered Claims Intelligence",
    description="Insurance claims risk prediction and process intelligence platform",
    version="2.0.0"
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router, prefix="/api", tags=["Upload"])
app.include_router(split.router, prefix="/api", tags=["Split"])
app.include_router(train.router, prefix="/api", tags=["Training"])
app.include_router(evaluate.router, prefix="/api", tags=["Evaluation"])
app.include_router(predict.router, prefix="/api", tags=["Prediction"])
app.include_router(simulator.router, prefix="/api", tags=["Simulator"])
app.include_router(claims.router, prefix="/api", tags=["Claims"])


@app.on_event("startup")
async def startup():
    """Initialize database, seed claims, and start auto-ingestion."""
    init_db()
    reset_demo()
    
    # Initialize recommendation engine
    from app.core.recommendations import get_recommendation_engine
    engine = get_recommendation_engine()
    if engine.enabled:
        print("✓ LLM recommendations enabled (Claude API)")
    else:
        print("⚠ LLM recommendations disabled (using fallback rules)")
    
    # Seed initial claims for the dashboard
    from app.core.claims_engine import generate_seed_claims, get_ingestion_engine
    seed_claims = generate_seed_claims(count=15)
    for claim in seed_claims:
        save_claim(**claim)
    print(f"✓ Seeded {len(seed_claims)} P&C claims (15-stage lifecycle)")
    
    # Start auto-ingestion engine
    ingestion = get_ingestion_engine()
    await ingestion.start()


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "FD PrediX — AI-Powered Claims Intelligence",
        "version": "2.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
