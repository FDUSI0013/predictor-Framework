"""
Claims Engine — P&C Insurance Claims Generator and Auto-Ingestion System.
Generates realistic Property & Casualty claim data with 15-stage lifecycle
and uses the stage analyzer for AI-driven risk predictions.
"""
import random
import uuid
import asyncio
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any

from app.core.stage_analyzer import (
    PC_STAGES, STAGE_COUNT,
    analyze_all_stages, compute_overall_risk_score, get_all_stage_names,
)

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────

# Single claim type
CLAIM_TYPE = "Property & Casualty (P&C)"

# P&C incident types
INCIDENT_TYPES = [
    "Fire", "Storm/Wind", "Water Damage", "Vandalism",
    "Theft", "Hail Damage", "Lightning", "Structural Collapse",
    "Burst Pipe", "Smoke Damage",
]

# Property types
PROPERTY_TYPES = [
    "Single Family Home", "Condominium", "Townhouse", "Commercial Building",
    "Apartment Complex", "Warehouse", "Retail Store", "Office Building",
]

# Realistic claimant names
FIRST_NAMES = [
    "James", "Sarah", "Michael", "Emily", "Robert", "Jessica", "David",
    "Ashley", "William", "Amanda", "Richard", "Stephanie", "Joseph",
    "Jennifer", "Thomas", "Elizabeth", "Daniel", "Melissa", "Matthew",
    "Nicole", "Andrew", "Michelle", "Christopher", "Laura", "Kevin",
    "Rachel", "Brian", "Samantha", "Mark", "Catherine",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Anderson", "Taylor", "Thomas",
    "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White",
    "Lopez", "Lee", "Harris", "Clark", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright",
]

# Street names for addresses
STREETS = [
    "Oak Street", "Maple Avenue", "Cedar Lane", "Pine Drive", "Elm Court",
    "Washington Blvd", "Lincoln Road", "Main Street", "Park Avenue",
    "Highland Drive", "Sunrise Way", "Lakeview Terrace", "River Road",
    "Forest Hill Drive", "Meadow Lane", "Sunset Boulevard",
]

CITIES = [
    "Springfield", "Riverside", "Fairview", "Georgetown", "Franklin",
    "Clinton", "Madison", "Arlington", "Burlington", "Chester",
    "Dover", "Hartford", "Jackson", "Kingston", "Lancaster",
]

STATES = ["CA", "TX", "FL", "NY", "IL", "PA", "OH", "GA", "NC", "MI",
          "NJ", "VA", "WA", "AZ", "MA", "TN", "IN", "MO", "MD", "WI"]

# Agent names
AGENTS = ["Agent_A", "Agent_B", "Agent_C", "Senior_Agent", "Field_Adjuster"]
MANAGERS = ["Manager_1", "Manager_2"]


def generate_claim_id() -> str:
    """Generate a realistic P&C claim ID."""
    num = random.randint(10000, 99999)
    return f"PC-2026-{num}"


def generate_claimant_name() -> str:
    """Generate a realistic claimant name."""
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def generate_policy_number() -> str:
    """Generate a realistic policy number."""
    return f"POL-{random.choice(STATES)}-{random.randint(100000, 999999)}"


def generate_property_address() -> str:
    """Generate a realistic property address."""
    num = random.randint(100, 9999)
    street = random.choice(STREETS)
    city = random.choice(CITIES)
    state = random.choice(STATES)
    zipcode = random.randint(10000, 99999)
    return f"{num} {street}, {city}, {state} {zipcode}"


def generate_claim_amount() -> float:
    """Generate a realistic P&C claim amount ($5K-$500K)."""
    # Weighted toward lower amounts (more realistic distribution)
    r = random.random()
    if r < 0.4:
        return round(random.uniform(5000, 25000), 2)
    elif r < 0.7:
        return round(random.uniform(25000, 75000), 2)
    elif r < 0.85:
        return round(random.uniform(75000, 150000), 2)
    elif r < 0.95:
        return round(random.uniform(150000, 300000), 2)
    else:
        return round(random.uniform(300000, 500000), 2)


def risk_level_from_score(score: float) -> str:
    """Convert overall risk score (0-100) to level string."""
    if score >= 70:
        return "CRITICAL"
    elif score >= 50:
        return "HIGH"
    elif score >= 30:
        return "MEDIUM"
    else:
        return "LOW"


def predict_outcome(overall_risk: float) -> tuple:
    """Predict claim outcome based on overall risk score."""
    if overall_risk >= 65:
        return "Rejection", min(0.95, 0.5 + overall_risk / 200)
    elif overall_risk >= 40:
        # Could go either way
        if random.random() > 0.5:
            return "Approval", min(0.90, 0.55 + (100 - overall_risk) / 200)
        else:
            return "Rejection", min(0.85, 0.45 + overall_risk / 200)
    else:
        return "Approval", min(0.95, 0.65 + (100 - overall_risk) / 200)


def generate_single_claim(submitted_time: Optional[datetime] = None) -> Dict[str, Any]:
    """Generate a single synthetic P&C claim with full 15-stage analysis."""
    claim_id = generate_claim_id()
    claimant = generate_claimant_name()
    amount = generate_claim_amount()
    incident_type = random.choice(INCIDENT_TYPES)
    property_type = random.choice(PROPERTY_TYPES)
    property_address = generate_property_address()
    policy_number = generate_policy_number()

    # Random current stage (weighted toward earlier stages for active claims)
    weights = [4, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1]
    current_stage_number = random.choices(range(1, STAGE_COUNT + 1), weights=weights, k=1)[0]
    current_stage_name = PC_STAGES[current_stage_number - 1]["name"]

    # Generate timestamps
    if submitted_time is None:
        submitted_time = datetime.now() - timedelta(
            hours=random.randint(1, 72),
            minutes=random.randint(0, 59),
        )

    # FNOL delay (hours between incident and first notice)
    fnol_delay_hours = random.randint(0, 96)
    has_documentation = random.random() > 0.3  # 70% have docs
    prior_claims = random.choices([0, 1, 2, 3, 4], weights=[40, 30, 15, 10, 5], k=1)[0]

    # Build claim data for analysis
    claim_data = {
        "claim_id": claim_id,
        "amount": amount,
        "incident_type": incident_type,
        "current_stage_number": current_stage_number,
        "has_documentation": has_documentation,
        "prior_claims": prior_claims,
        "fnol_delay_hours": fnol_delay_hours,
    }

    # Run AI analysis on all 15 stages
    stage_analyses = analyze_all_stages(claim_data)
    overall_risk = compute_overall_risk_score(stage_analyses)
    risk_level = risk_level_from_score(overall_risk)
    predicted_outcome, outcome_prob = predict_outcome(overall_risk)

    # Generate events for completed stages
    events = []
    current_time = submitted_time
    for i in range(1, current_stage_number + 1):
        stage_info = PC_STAGES[i - 1]
        resource = "Customer" if i == 1 else random.choice(AGENTS)
        if i >= 14:
            resource = random.choice(MANAGERS)
        events.append({
            "stage_number": i,
            "stage_name": stage_info["name"],
            "timestamp": current_time.isoformat(),
            "resource": resource,
        })
        current_time += timedelta(
            hours=random.randint(2, 48),
            minutes=random.randint(0, 59),
        )

    agent = random.choice(AGENTS)

    # Build top-level risk factors and recommendations from highest-risk stages
    top_risk_stages = sorted(stage_analyses, key=lambda s: s["failure_probability"], reverse=True)[:3]
    risk_factors = []
    ai_recommendations = []
    for trs in top_risk_stages:
        if trs["failure_probability"] > 25:
            risk_factors.extend(trs["risk_signals"][:2])
            ai_recommendations.extend(trs["preventive_actions"][:2])

    if not risk_factors:
        risk_factors = ["Standard processing — no significant risk indicators"]
    if not ai_recommendations:
        ai_recommendations = ["Low risk — eligible for expedited processing"]

    return {
        "claim_id": claim_id,
        "claimant_name": claimant,
        "claim_type": CLAIM_TYPE,
        "amount": amount,
        "incident_type": incident_type,
        "property_type": property_type,
        "property_address": property_address,
        "policy_number": policy_number,
        "submitted_at": submitted_time.isoformat(),
        "current_stage": current_stage_name,
        "current_stage_number": current_stage_number,
        "overall_risk_score": overall_risk,
        "risk_level": risk_level,
        "risk_factors": json.dumps(risk_factors[:4]),
        "predicted_outcome": predicted_outcome,
        "outcome_probability": round(outcome_prob, 3),
        "assigned_agent": agent,
        "ai_recommendations": json.dumps(ai_recommendations[:4]),
        "events_json": json.dumps(events),
        "stage_analyses_json": json.dumps(stage_analyses),
    }


def generate_claim_from_submission(form_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate a claim from customer portal form submission.
    Uses the form data to create a realistic claim starting at stage 1.
    """
    claim_id = generate_claim_id()
    submitted_time = datetime.now()

    claimant_name = form_data.get("claimant_name", generate_claimant_name())
    amount = float(form_data.get("estimated_damage", random.uniform(5000, 100000)))
    incident_type = form_data.get("incident_type", random.choice(INCIDENT_TYPES))
    property_type = form_data.get("property_type", random.choice(PROPERTY_TYPES))
    property_address = form_data.get("property_address", generate_property_address())
    policy_number = form_data.get("policy_number", generate_policy_number())

    # New claims always start at stage 1
    current_stage_number = 1
    current_stage_name = PC_STAGES[0]["name"]

    # FNOL delay from form
    incident_date_str = form_data.get("incident_date")
    if incident_date_str:
        try:
            incident_date = datetime.fromisoformat(incident_date_str)
            fnol_delay_hours = max(0, int((submitted_time - incident_date).total_seconds() / 3600))
        except (ValueError, TypeError):
            fnol_delay_hours = random.randint(0, 48)
    else:
        fnol_delay_hours = random.randint(0, 48)

    has_documentation = form_data.get("has_documentation", False)
    prior_claims = random.randint(0, 3)

    claim_data = {
        "claim_id": claim_id,
        "amount": amount,
        "incident_type": incident_type,
        "current_stage_number": current_stage_number,
        "has_documentation": has_documentation,
        "prior_claims": prior_claims,
        "fnol_delay_hours": fnol_delay_hours,
    }

    stage_analyses = analyze_all_stages(claim_data)
    overall_risk = compute_overall_risk_score(stage_analyses)
    risk_level = risk_level_from_score(overall_risk)
    predicted_outcome, outcome_prob = predict_outcome(overall_risk)

    events = [{
        "stage_number": 1,
        "stage_name": current_stage_name,
        "timestamp": submitted_time.isoformat(),
        "resource": "Customer",
    }]

    # Build top-level risk factors and recommendations
    top_risk_stages = sorted(stage_analyses, key=lambda s: s["failure_probability"], reverse=True)[:3]
    risk_factors = []
    ai_recommendations = []
    for trs in top_risk_stages:
        if trs["failure_probability"] > 25:
            risk_factors.extend(trs["risk_signals"][:2])
            ai_recommendations.extend(trs["preventive_actions"][:2])

    if not risk_factors:
        risk_factors = ["Standard processing — no significant risk indicators"]
    if not ai_recommendations:
        ai_recommendations = ["Low risk — eligible for expedited processing"]

    agent = random.choice(AGENTS)

    return {
        "claim_id": claim_id,
        "claimant_name": claimant_name,
        "claim_type": CLAIM_TYPE,
        "amount": amount,
        "incident_type": incident_type,
        "property_type": property_type,
        "property_address": property_address,
        "policy_number": policy_number,
        "submitted_at": submitted_time.isoformat(),
        "current_stage": current_stage_name,
        "current_stage_number": current_stage_number,
        "overall_risk_score": overall_risk,
        "risk_level": risk_level,
        "risk_factors": json.dumps(risk_factors[:4]),
        "predicted_outcome": predicted_outcome,
        "outcome_probability": round(outcome_prob, 3),
        "assigned_agent": agent,
        "ai_recommendations": json.dumps(ai_recommendations[:4]),
        "events_json": json.dumps(events),
        "stage_analyses_json": json.dumps(stage_analyses),
    }


def generate_seed_claims(count: int = 15) -> List[Dict[str, Any]]:
    """Generate initial batch of P&C claims for dashboard seeding."""
    claims = []
    for i in range(count):
        submitted = datetime.now() - timedelta(
            hours=random.randint(2, 96),
            minutes=random.randint(0, 59),
        )
        claims.append(generate_single_claim(submitted))
    return claims


# ─────────────────────────────────────────────────────────────────────────────
# AUTO-INGESTION ENGINE
# ─────────────────────────────────────────────────────────────────────────────

class AutoIngestionEngine:
    """Background engine that periodically ingests new P&C claims."""

    def __init__(self, interval_min: int = 45, interval_max: int = 90):
        self.interval_min = interval_min
        self.interval_max = interval_max
        self.running = False
        self._task = None
        self.ingested_count = 0
        self.last_ingested_at = None

    async def start(self):
        """Start the auto-ingestion background loop."""
        if self.running:
            return
        self.running = True
        self._task = asyncio.create_task(self._ingestion_loop())
        print("✓ Auto-ingestion engine started (P&C claims)")

    async def stop(self):
        """Stop the auto-ingestion engine."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        print("⚠ Auto-ingestion engine stopped")

    async def _ingestion_loop(self):
        """Main ingestion loop."""
        from app.database import save_claim, enforce_claim_retention_limit

        while self.running:
            try:
                wait_time = random.randint(self.interval_min, self.interval_max)
                await asyncio.sleep(wait_time)

                if not self.running:
                    break

                # Generate 1-3 new P&C claims
                count = random.randint(1, 3)
                for _ in range(count):
                    claim = generate_single_claim()
                    save_claim(**claim)
                    self.ingested_count += 1
                
                # Enforce rolling data retention (max 50 active claims)
                try:
                    enforce_claim_retention_limit(50)
                except Exception as e:
                    print(f"Data retention error: {e}")

                self.last_ingested_at = datetime.now().isoformat()
                print(f"📋 Auto-ingested {count} new P&C claim(s) (total: {self.ingested_count})")

            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Auto-ingestion error: {e}")
                await asyncio.sleep(10)

    async def manual_ingest(self, count: int = 3) -> List[Dict[str, Any]]:
        """Manually trigger ingestion of N P&C claims."""
        from app.database import save_claim

        claims = []
        for _ in range(count):
            claim = generate_single_claim()
            save_claim(**claim)
            claims.append(claim)
            self.ingested_count += 1

        self.last_ingested_at = datetime.now().isoformat()
        print(f"📋 Manually ingested {count} P&C claim(s)")
        return claims


# Singleton
_engine: Optional[AutoIngestionEngine] = None


def get_ingestion_engine() -> AutoIngestionEngine:
    """Get the singleton auto-ingestion engine."""
    global _engine
    if _engine is None:
        _engine = AutoIngestionEngine()
    return _engine
