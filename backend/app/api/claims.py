"""
Claims API endpoints — P&C Insurance Claims with 15-Stage Lifecycle.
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
    get_ingestion_engine, generate_single_claim, generate_claim_from_submission
)
from app.core.stage_analyzer import (
    PC_STAGES, STAGE_COUNT, analyze_single_stage, get_all_stage_names
)

router = APIRouter()


# ─────────────────────────────────────────────────────────────────────────────
# Response Models
# ─────────────────────────────────────────────────────────────────────────────

class ClaimResponse(BaseModel):
    claim_id: str
    claimant_name: str
    claim_type: str
    amount: float
    incident_type: str = ""
    property_type: str = ""
    property_address: str = ""
    policy_number: str = ""
    submitted_at: str
    current_stage: str
    current_stage_number: int = 1
    overall_risk_score: float = 0
    risk_level: str
    risk_factors: list
    predicted_outcome: str
    outcome_probability: float
    assigned_agent: str
    ai_recommendations: list
    events: list
    stage_analyses: list = []
    created_at: Optional[str] = None


class ClaimSubmission(BaseModel):
    claimant_name: str
    policy_number: str = ""
    incident_type: str = "Other"
    incident_date: str = ""
    incident_description: str = ""
    property_type: str = ""
    property_address: str = ""
    estimated_damage: float = 0
    has_documentation: bool = False
    email: str = ""
    phone: str = ""


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _format_claim(row: dict) -> dict:
    """Format a claim database row for API response."""
    return {
        "claim_id": row["claim_id"],
        "claimant_name": row["claimant_name"],
        "claim_type": row["claim_type"],
        "amount": row["amount"],
        "incident_type": row.get("incident_type", ""),
        "property_type": row.get("property_type", ""),
        "property_address": row.get("property_address", ""),
        "policy_number": row.get("policy_number", ""),
        "submitted_at": row["submitted_at"],
        "current_stage": row.get("current_stage", ""),
        "current_stage_number": row.get("current_stage_number", 1),
        "overall_risk_score": row.get("overall_risk_score", 0),
        "risk_level": row["risk_level"],
        "risk_factors": json.loads(row.get("risk_factors", "[]")),
        "predicted_outcome": row["predicted_outcome"],
        "outcome_probability": row["outcome_probability"],
        "assigned_agent": row["assigned_agent"],
        "ai_recommendations": json.loads(row.get("ai_recommendations", "[]")),
        "events": json.loads(row.get("events_json", "[]")),
        "stage_analyses": json.loads(row.get("stage_analyses_json", "[]")),
        "created_at": row.get("created_at"),
    }


def _format_claim_direct(claim: dict) -> dict:
    """Format a claim dict (not from DB) for API response."""
    return {
        "claim_id": claim["claim_id"],
        "claimant_name": claim["claimant_name"],
        "claim_type": claim["claim_type"],
        "amount": claim["amount"],
        "incident_type": claim.get("incident_type", ""),
        "property_type": claim.get("property_type", ""),
        "property_address": claim.get("property_address", ""),
        "policy_number": claim.get("policy_number", ""),
        "submitted_at": claim["submitted_at"],
        "current_stage": claim.get("current_stage", ""),
        "current_stage_number": claim.get("current_stage_number", 1),
        "overall_risk_score": claim.get("overall_risk_score", 0),
        "risk_level": claim["risk_level"],
        "risk_factors": json.loads(claim.get("risk_factors", "[]")),
        "predicted_outcome": claim["predicted_outcome"],
        "outcome_probability": claim["outcome_probability"],
        "assigned_agent": claim["assigned_agent"],
        "ai_recommendations": json.loads(claim.get("ai_recommendations", "[]")),
        "events": json.loads(claim.get("events_json", "[]")),
        "stage_analyses": json.loads(claim.get("stage_analyses_json", "[]")),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/claims/")
async def list_claims(
    stage: Optional[str] = Query(None, description="Filter by current stage"),
    risk_level: Optional[str] = Query(None, description="Filter by risk level"),
    limit: int = Query(100, ge=1, le=500),
):
    """List all active P&C claims with stage and risk scores."""
    rows = get_all_claims(limit=limit, stage_filter=stage, risk_filter=risk_level)
    return [_format_claim(r) for r in rows]


@router.get("/claims/stats")
async def claims_stats():
    """Get KPI summary statistics."""
    stats = get_claims_stats()
    return stats


@router.get("/claims/stages")
async def list_stages():
    """Get all 15 P&C claim lifecycle stages."""
    return {"stages": PC_STAGES, "total": STAGE_COUNT}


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
    """Get detailed claim view with full AI analysis and stage data."""
    row = get_claim(claim_id)
    if not row:
        raise HTTPException(status_code=404, detail="Claim not found")
    return _format_claim(row)


@router.get("/claims/{claim_id}/stages")
async def get_claim_stages(claim_id: str):
    """Get all 15 stage analyses for a claim."""
    row = get_claim(claim_id)
    if not row:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    stages = json.loads(row.get("stage_analyses_json", "[]"))
    return {
        "claim_id": claim_id,
        "current_stage_number": row.get("current_stage_number", 1),
        "overall_risk_score": row.get("overall_risk_score", 0),
        "stages": stages,
    }


@router.get("/claims/{claim_id}/stages/{stage_number}")
async def get_claim_stage_detail(claim_id: str, stage_number: int):
    """Get single stage analysis detail for a claim."""
    if stage_number < 1 or stage_number > STAGE_COUNT:
        raise HTTPException(status_code=400, detail=f"Stage number must be 1-{STAGE_COUNT}")
    
    row = get_claim(claim_id)
    if not row:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    stages = json.loads(row.get("stage_analyses_json", "[]"))
    if stages and len(stages) >= stage_number:
        return stages[stage_number - 1]
    
    # Generate on-the-fly if not stored
    claim_data = {
        "claim_id": claim_id,
        "amount": row["amount"],
        "incident_type": row.get("incident_type", "Other"),
        "current_stage_number": row.get("current_stage_number", 1),
    }
    return analyze_single_stage(stage_number, claim_data)


@router.post("/claims/submit")
async def submit_claim(submission: ClaimSubmission):
    """Customer claim submission — generates claim with full AI analysis."""
    form_data = submission.dict()
    claim = generate_claim_from_submission(form_data)
    save_claim(**claim)
    
    return {
        "message": "Claim submitted successfully. FD PrediX AI analysis initiated.",
        "claim": _format_claim_direct(claim),
    }


@router.post("/claims/ingest")
async def trigger_ingestion(count: int = Query(3, ge=1, le=10)):
    """Manually trigger ingestion of new P&C claims."""
    engine = get_ingestion_engine()
    claims = await engine.manual_ingest(count)
    return {
        "ingested": len(claims),
        "claims": [_format_claim_direct(c) for c in claims],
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
