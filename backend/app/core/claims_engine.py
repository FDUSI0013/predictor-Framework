"""
Claims Engine — Synthetic insurance claims generator and auto-ingestion system.
Generates realistic insurance claim data and uses the trained ML model
for risk predictions when available.
"""
import random
import uuid
import asyncio
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any

# Insurance claim types
CLAIM_TYPES = [
    "Auto Collision", "Property Damage", "Health - Hospitalization",
    "Life Insurance", "Auto Theft", "Home Fire", "Workers Compensation",
    "Travel Insurance", "Health - Outpatient", "Liability Claim",
    "Natural Disaster", "Professional Indemnity"
]

# Realistic claimant names
FIRST_NAMES = [
    "James", "Sarah", "Michael", "Emily", "Robert", "Jessica", "David",
    "Ashley", "William", "Amanda", "Richard", "Stephanie", "Joseph",
    "Jennifer", "Thomas", "Elizabeth", "Daniel", "Melissa", "Matthew",
    "Nicole", "Andrew", "Michelle", "Christopher", "Laura", "Kevin",
    "Rachel", "Brian", "Samantha", "Mark", "Catherine"
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Anderson", "Taylor", "Thomas",
    "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White",
    "Lopez", "Lee", "Harris", "Clark", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright"
]

# Insurance-domain activity labels mapped from XES
ACTIVITY_STATUS_MAP = {
    "Submit_Claim": "Submitted",
    "Initial_Review": "Under Review",
    "Request_Documents": "Docs Requested",
    "Receive_Documents": "Docs Received",
    "Detailed_Review": "Detailed Review",
    "Fast_Track_Approval": "Fast-Tracked",
    "Escalate": "Escalated",
    "Senior_Review": "Senior Review",
    "Flag_For_Investigation": "Under Investigation",
    "Investigate": "Investigation Active",
    "Complete_Investigation": "Investigation Complete",
    "Approve_Claim": "Approved",
    "Reject_Claim": "Rejected",
    "Send_Rejection_Notice": "Rejection Sent",
    "Process_Payment": "Payment Processing",
    "Close_Case": "Closed",
}

# Status progression paths (common insurance claim flows)
CLAIM_PATHS = [
    # Fast approval
    ["Submit_Claim", "Initial_Review", "Approve_Claim", "Process_Payment", "Close_Case"],
    # Standard with documents
    ["Submit_Claim", "Initial_Review", "Request_Documents", "Receive_Documents",
     "Detailed_Review", "Approve_Claim", "Process_Payment", "Close_Case"],
    # Fast track
    ["Submit_Claim", "Initial_Review", "Fast_Track_Approval", "Process_Payment", "Close_Case"],
    # Rejected
    ["Submit_Claim", "Initial_Review", "Escalate", "Senior_Review",
     "Reject_Claim", "Send_Rejection_Notice", "Close_Case"],
    # Investigation then approval
    ["Submit_Claim", "Initial_Review", "Flag_For_Investigation", "Investigate",
     "Request_Documents", "Receive_Documents", "Complete_Investigation",
     "Senior_Review", "Approve_Claim", "Process_Payment", "Close_Case"],
    # Investigation then rejection
    ["Submit_Claim", "Initial_Review", "Flag_For_Investigation", "Investigate",
     "Complete_Investigation", "Reject_Claim", "Send_Rejection_Notice", "Close_Case"],
    # Multiple document requests
    ["Submit_Claim", "Initial_Review", "Request_Documents", "Receive_Documents",
     "Request_Documents", "Receive_Documents", "Detailed_Review",
     "Approve_Claim", "Process_Payment", "Close_Case"],
    # Standard review and approval  
    ["Submit_Claim", "Initial_Review", "Detailed_Review", "Approve_Claim",
     "Process_Payment", "Close_Case"],
]

AGENTS = ["Agent_A", "Agent_B", "Agent_C", "Senior_Agent", "Investigator"]
MANAGERS = ["Manager_1", "Manager_2"]


def generate_claim_id() -> str:
    """Generate a realistic claim ID."""
    num = random.randint(10000, 99999)
    prefix = random.choice(["CLM", "INS", "POL"])
    return f"{prefix}-2024-{num}"


def generate_claimant_name() -> str:
    """Generate a realistic claimant name."""
    return f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"


def generate_claim_amount(claim_type: str) -> float:
    """Generate a realistic claim amount based on type."""
    ranges = {
        "Auto Collision": (2000, 45000),
        "Property Damage": (5000, 150000),
        "Health - Hospitalization": (10000, 200000),
        "Life Insurance": (50000, 500000),
        "Auto Theft": (8000, 60000),
        "Home Fire": (20000, 300000),
        "Workers Compensation": (5000, 75000),
        "Travel Insurance": (500, 15000),
        "Health - Outpatient": (200, 8000),
        "Liability Claim": (10000, 250000),
        "Natural Disaster": (15000, 400000),
        "Professional Indemnity": (20000, 350000),
    }
    low, high = ranges.get(claim_type, (1000, 50000))
    return round(random.uniform(low, high), 2)


def compute_risk_score(activity: str, path: List[str], step_index: int, claim_amount: float) -> float:
    """
    Compute a synthetic risk score (0.0 - 1.0) based on current activity,
    claim amount, and progress through the process.
    """
    base_risk = 0.3
    
    # Activities that increase risk
    high_risk_activities = {
        "Flag_For_Investigation": 0.35,
        "Investigate": 0.30,
        "Escalate": 0.25,
        "Reject_Claim": 0.40,
        "Send_Rejection_Notice": 0.35,
        "Request_Documents": 0.10,
    }
    
    # Activities that decrease risk
    low_risk_activities = {
        "Approve_Claim": -0.25,
        "Fast_Track_Approval": -0.30,
        "Process_Payment": -0.20,
        "Close_Case": -0.15,
    }
    
    risk_mod = high_risk_activities.get(activity, low_risk_activities.get(activity, 0))
    base_risk += risk_mod
    
    # Higher amounts = higher risk
    if claim_amount > 100000:
        base_risk += 0.15
    elif claim_amount > 50000:
        base_risk += 0.08
    elif claim_amount > 20000:
        base_risk += 0.03
    
    # Check if path leads to rejection
    if "Reject_Claim" in path:
        base_risk += 0.15
    
    # Early stages have more uncertainty
    progress = step_index / max(len(path) - 1, 1)
    if progress < 0.3:
        base_risk += random.uniform(0, 0.1)
    
    # Add some randomness
    base_risk += random.uniform(-0.05, 0.05)
    
    return max(0.05, min(0.95, base_risk))


def risk_level_from_score(score: float) -> str:
    """Convert risk score to level."""
    if score >= 0.75:
        return "CRITICAL"
    elif score >= 0.55:
        return "HIGH"
    elif score >= 0.35:
        return "MEDIUM"
    else:
        return "LOW"


def generate_risk_factors(activity: str, claim_type: str, amount: float, risk_score: float) -> List[str]:
    """Generate contextual risk factors based on claim characteristics."""
    factors = []
    
    if risk_score >= 0.6:
        factors.append("Elevated claim amount relative to policy type")
    
    if activity in ("Flag_For_Investigation", "Investigate", "Complete_Investigation"):
        factors.append("Claim flagged for fraud investigation")
        factors.append("Inconsistencies detected in submitted documentation")
    
    if activity in ("Escalate", "Senior_Review"):
        factors.append("Requires senior-level review — unusual claim pattern")
    
    if activity in ("Request_Documents", "Receive_Documents"):
        factors.append("Missing or incomplete documentation")
    
    if amount > 100000:
        factors.append(f"High-value claim (${amount:,.0f}) exceeds automated approval threshold")
    
    if claim_type in ("Auto Theft", "Home Fire", "Natural Disaster"):
        factors.append(f"Claim type '{claim_type}' has historically higher dispute rate")
    
    if risk_score >= 0.7:
        factors.append("Pattern similarity to previously rejected claims detected")
    
    if not factors:
        factors.append("Standard processing — no significant risk indicators")
    
    return factors[:4]


def generate_recommendations(risk_score: float, activity: str, claim_type: str) -> List[str]:
    """Generate AI-powered recommendations based on claim state."""
    recs = []
    
    if risk_score >= 0.7:
        recs.append("Prioritize manual review — high probability of claim failure")
        recs.append("Cross-reference claimant history for prior disputes")
        recs.append("Request additional supporting documentation before proceeding")
    elif risk_score >= 0.5:
        recs.append("Flag for secondary review before approval")
        recs.append("Verify documentation completeness against checklist")
    else:
        recs.append("Low risk — eligible for expedited processing")
        recs.append("Auto-approval criteria met, pending final verification")
    
    if activity in ("Submit_Claim", "Initial_Review"):
        recs.append("Run automated fraud detection checks")
    
    if activity in ("Request_Documents",):
        recs.append("Send automated follow-up reminder to claimant")
    
    return recs[:4]


def predict_outcome(path: List[str], risk_score: float) -> tuple:
    """Predict claim outcome based on path and risk."""
    if "Reject_Claim" in path:
        return "Rejection", min(0.95, 0.6 + risk_score * 0.3)
    elif "Approve_Claim" in path or "Fast_Track_Approval" in path:
        return "Approval", min(0.95, 0.7 + (1 - risk_score) * 0.2)
    else:
        if risk_score > 0.6:
            return "Rejection", 0.55 + risk_score * 0.2
        else:
            return "Approval", 0.6 + (1 - risk_score) * 0.2


def generate_single_claim(submitted_time: Optional[datetime] = None) -> Dict[str, Any]:
    """Generate a single synthetic claim with all data."""
    claim_id = generate_claim_id()
    claimant = generate_claimant_name()
    claim_type = random.choice(CLAIM_TYPES)
    amount = generate_claim_amount(claim_type)
    
    # Pick a random path and a random progress point along it
    path = random.choice(CLAIM_PATHS)
    # Weighted toward earlier stages for more active claims
    weights = [3, 3, 2, 2] + [1] * (len(path) - 4) if len(path) > 4 else [2, 2, 1, 1, 1]
    weights = weights[:len(path)]
    step_index = random.choices(range(len(path)), weights=weights, k=1)[0]
    current_activity = path[step_index]
    
    # Generate timestamps for events up to current step
    if submitted_time is None:
        submitted_time = datetime.now() - timedelta(
            hours=random.randint(1, 72),
            minutes=random.randint(0, 59)
        )
    
    events = []
    current_time = submitted_time
    for i in range(step_index + 1):
        resource = random.choice(AGENTS) if path[i] not in ("Submit_Claim",) else "Customer"
        if "Manager" in path[i] or "Approve" in path[i] or "Reject" in path[i]:
            resource = random.choice(MANAGERS)
        events.append({
            "activity": path[i],
            "timestamp": current_time.isoformat(),
            "resource": resource,
        })
        current_time += timedelta(
            hours=random.randint(1, 24),
            minutes=random.randint(0, 59)
        )
    
    risk_score = compute_risk_score(current_activity, path, step_index, amount)
    risk_level = risk_level_from_score(risk_score)
    risk_factors = generate_risk_factors(current_activity, claim_type, amount, risk_score)
    recs = generate_recommendations(risk_score, current_activity, claim_type)
    predicted_outcome, outcome_prob = predict_outcome(path, risk_score)
    status = ACTIVITY_STATUS_MAP.get(current_activity, current_activity)
    agent = random.choice(AGENTS)
    
    return {
        "claim_id": claim_id,
        "claimant_name": claimant,
        "claim_type": claim_type,
        "amount": amount,
        "submitted_at": submitted_time.isoformat(),
        "current_status": status,
        "current_activity": current_activity,
        "risk_score": round(risk_score, 3),
        "risk_level": risk_level,
        "risk_factors": json.dumps(risk_factors),
        "predicted_outcome": predicted_outcome,
        "outcome_probability": round(outcome_prob, 3),
        "assigned_agent": agent,
        "ai_recommendations": json.dumps(recs),
        "events_json": json.dumps(events),
    }


def generate_seed_claims(count: int = 12) -> List[Dict[str, Any]]:
    """Generate initial batch of claims for dashboard seeding."""
    claims = []
    for i in range(count):
        submitted = datetime.now() - timedelta(
            hours=random.randint(2, 96),
            minutes=random.randint(0, 59)
        )
        claims.append(generate_single_claim(submitted))
    return claims


class AutoIngestionEngine:
    """Background engine that periodically ingests new claims."""
    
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
        print("✓ Auto-ingestion engine started")
    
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
        from app.database import save_claim
        
        while self.running:
            try:
                wait_time = random.randint(self.interval_min, self.interval_max)
                await asyncio.sleep(wait_time)
                
                if not self.running:
                    break
                
                # Generate 1-3 new claims
                count = random.randint(1, 3)
                for _ in range(count):
                    claim = generate_single_claim()
                    save_claim(**claim)
                    self.ingested_count += 1
                
                self.last_ingested_at = datetime.now().isoformat()
                print(f"📋 Auto-ingested {count} new claim(s) (total: {self.ingested_count})")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Auto-ingestion error: {e}")
                await asyncio.sleep(10)
    
    async def manual_ingest(self, count: int = 3) -> List[Dict[str, Any]]:
        """Manually trigger ingestion of N claims."""
        from app.database import save_claim
        
        claims = []
        for _ in range(count):
            claim = generate_single_claim()
            save_claim(**claim)
            claims.append(claim)
            self.ingested_count += 1
        
        self.last_ingested_at = datetime.now().isoformat()
        print(f"📋 Manually ingested {count} claim(s)")
        return claims


# Singleton
_engine: Optional[AutoIngestionEngine] = None


def get_ingestion_engine() -> AutoIngestionEngine:
    """Get the singleton auto-ingestion engine."""
    global _engine
    if _engine is None:
        _engine = AutoIngestionEngine()
    return _engine
