"""
Claims API endpoints — Insurance-domain interface for the dashboard.
"""
import json
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.database import (
    get_all_claims, get_claim, get_claims_stats,
    get_recent_claims, save_claim
)
from app.core.claims_engine import (
    get_ingestion_engine, generate_single_claim
)

router = APIRouter()


class ClaimResponse(BaseModel):
    claim_id: str
    claimant_name: str
    claim_type: str
    amount: float
    submitted_at: str
    current_status: str
    current_activity: str
    risk_score: float
    risk_level: str
    risk_factors: list
    predicted_outcome: str
    outcome_probability: float
    assigned_agent: str
    ai_recommendations: list
    events: list
    created_at: Optional[str] = None


def _format_claim(row: dict) -> dict:
    """Format a claim database row for API response."""
    return {
        "claim_id": row["claim_id"],
        "claimant_name": row["claimant_name"],
        "claim_type": row["claim_type"],
        "amount": row["amount"],
        "submitted_at": row["submitted_at"],
        "current_status": row["current_status"],
        "current_activity": row["current_activity"],
        "risk_score": row["risk_score"],
        "risk_level": row["risk_level"],
        "risk_factors": json.loads(row.get("risk_factors", "[]")),
        "predicted_outcome": row["predicted_outcome"],
        "outcome_probability": row["outcome_probability"],
        "assigned_agent": row["assigned_agent"],
        "ai_recommendations": json.loads(row.get("ai_recommendations", "[]")),
        "events": json.loads(row.get("events_json", "[]")),
        "created_at": row.get("created_at"),
    }


@router.get("/claims/")
async def list_claims(
    status: Optional[str] = Query(None, description="Filter by status"),
    risk_level: Optional[str] = Query(None, description="Filter by risk level"),
    limit: int = Query(100, ge=1, le=500),
):
    """List all active claims with status and risk scores."""
    rows = get_all_claims(limit=limit, status_filter=status, risk_filter=risk_level)
    return [_format_claim(r) for r in rows]


@router.get("/claims/stats")
async def claims_stats():
    """Get KPI summary statistics."""
    stats = get_claims_stats()
    return stats


@router.get("/claims/feed")
async def claims_feed(since_minutes: int = Query(5, ge=1, le=60)):
    """Get recently ingested claims for notification feed."""
    rows = get_recent_claims(minutes=since_minutes)
    engine = get_ingestion_engine()
    return {
        "claims": [_format_claim(r) for r in rows],
        "total_ingested": engine.ingested_count,
        "last_ingested_at": engine.last_ingested_at,
        "auto_ingestion_active": engine.running,
    }


@router.get("/claims/{claim_id}")
async def get_claim_detail(claim_id: str):
    """Get detailed claim view with full AI analysis."""
    row = get_claim(claim_id)
    if not row:
        raise HTTPException(status_code=404, detail="Claim not found")
    return _format_claim(row)


@router.post("/claims/ingest")
async def trigger_ingestion(count: int = Query(3, ge=1, le=10)):
    """Manually trigger ingestion of new claims."""
    engine = get_ingestion_engine()
    claims = await engine.manual_ingest(count)
    return {
        "ingested": len(claims),
        "claims": [_format_claim_direct(c) for c in claims],
    }


def _format_claim_direct(claim: dict) -> dict:
    """Format a claim dict (not from DB) for API response."""
    return {
        "claim_id": claim["claim_id"],
        "claimant_name": claim["claimant_name"],
        "claim_type": claim["claim_type"],
        "amount": claim["amount"],
        "submitted_at": claim["submitted_at"],
        "current_status": claim["current_status"],
        "current_activity": claim["current_activity"],
        "risk_score": claim["risk_score"],
        "risk_level": claim["risk_level"],
        "risk_factors": json.loads(claim.get("risk_factors", "[]")),
        "predicted_outcome": claim["predicted_outcome"],
        "outcome_probability": claim["outcome_probability"],
        "assigned_agent": claim["assigned_agent"],
        "ai_recommendations": json.loads(claim.get("ai_recommendations", "[]")),
        "events": json.loads(claim.get("events_json", "[]")),
    }


@router.post("/claims/ingestion/start")
async def start_ingestion():
    """Start the auto-ingestion background engine."""
    engine = get_ingestion_engine()
    await engine.start()
    return {"status": "started", "message": "Auto-ingestion engine is now running"}


@router.post("/claims/ingestion/stop")
async def stop_ingestion():
    """Stop the auto-ingestion background engine."""
    engine = get_ingestion_engine()
    await engine.stop()
    return {"status": "stopped", "message": "Auto-ingestion engine stopped"}


@router.get("/claims/ingestion/status")
async def ingestion_status():
    """Get auto-ingestion engine status."""
    engine = get_ingestion_engine()
    return {
        "running": engine.running,
        "total_ingested": engine.ingested_count,
        "last_ingested_at": engine.last_ingested_at,
    }
