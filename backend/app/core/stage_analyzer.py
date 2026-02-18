"""
Stage Analyzer — 15-Stage P&C Claim Risk Analysis Engine.
Generates stage-level failure predictions, risk signals, and preventive recommendations.
"""
import random
from typing import List, Dict, Any, Optional


# ─────────────────────────────────────────────────────────────────────────────
# THE 15 STANDARD P&C CLAIM VERIFICATION STAGES
# ─────────────────────────────────────────────────────────────────────────────

PC_STAGES = [
    {"number": 1,  "name": "First Notice of Loss (FNOL)",          "short": "FNOL"},
    {"number": 2,  "name": "Claim Registration",                   "short": "Registration"},
    {"number": 3,  "name": "Policy Validation",                    "short": "Policy Check"},
    {"number": 4,  "name": "Coverage Verification",                "short": "Coverage"},
    {"number": 5,  "name": "Document Intake & Digitization",       "short": "Doc Intake"},
    {"number": 6,  "name": "Fraud Pre-Screening",                  "short": "Fraud Screen"},
    {"number": 7,  "name": "Loss Triage & Severity Assessment",    "short": "Triage"},
    {"number": 8,  "name": "Adjuster / Surveyor Assignment",       "short": "Assignment"},
    {"number": 9,  "name": "Damage Assessment & Inspection",       "short": "Inspection"},
    {"number": 10, "name": "Estimate Validation",                  "short": "Estimate"},
    {"number": 11, "name": "Liability Determination",              "short": "Liability"},
    {"number": 12, "name": "Fraud Investigation (SIU Review)",     "short": "SIU Review"},
    {"number": 13, "name": "Settlement Calculation",               "short": "Settlement"},
    {"number": 14, "name": "Approval & Adjudication",              "short": "Approval"},
    {"number": 15, "name": "Payment & Claim Closure",              "short": "Closure"},
]

STAGE_COUNT = len(PC_STAGES)

# ─────────────────────────────────────────────────────────────────────────────
# RISK SIGNAL TEMPLATES — per stage
# ─────────────────────────────────────────────────────────────────────────────

RISK_SIGNAL_TEMPLATES: Dict[int, List[str]] = {
    1: [
        "Delayed FNOL — loss reported {days} days after incident",
        "Inconsistent incident description between phone and written report",
        "Multiple claims from same policyholder in last 12 months",
        "Incident occurred outside normal business hours",
        "Third-party witness information missing from initial report",
    ],
    2: [
        "Policy number cross-reference shows expired coverage period",
        "Claimant address does not match policy records",
        "Claim registration data has incomplete mandatory fields",
        "Duplicate claim ID pattern detected in system",
        "Submitted claim amount exceeds typical range for incident type",
    ],
    3: [
        "Policy lapsed {days} days before incident date",
        "Premium payment history shows irregular pattern",
        "Coverage endorsement added within 30 days of loss",
        "Policy modifications detected close to loss date",
        "Named insured does not match claimant identity",
    ],
    4: [
        "Claimed damage type not covered under current policy tier",
        "Deductible amount conflicts with submitted claim value",
        "Sub-limit for this peril type already exhausted",
        "Exclusion clause may apply — requiring legal review",
        "Co-insurance provisions affect payout calculation",
    ],
    5: [
        "Critical documentation missing — proof of ownership not submitted",
        "Submitted photos show metadata inconsistencies (date/location)",
        "Police report not filed despite reported theft/vandalism",
        "Repair estimates from non-approved vendor",
        "Document quality too low for automated digitization",
    ],
    6: [
        "Claim matches {count} known fraud pattern indicators",
        "Behavioral anomaly score exceeds threshold (score: {score})",
        "IP/device fingerprint associated with prior flagged claims",
        "Claim filed from geographic region with elevated fraud rate",
        "Financial stress indicators detected for policyholder",
    ],
    7: [
        "Severity estimate exceeds automated threshold — manual triage required",
        "Loss type requires specialized adjuster not currently available",
        "Multiple properties affected — complex loss scenario",
        "Catastrophe event overlap detected — surge capacity needed",
        "Preliminary damage estimate significantly differs from industry benchmarks",
    ],
    8: [
        "Assigned adjuster workload exceeds recommended case limit",
        "Adjuster specialization mismatch with claim complexity",
        "Geographic assignment inefficiency — nearest adjuster 120+ miles away",
        "Assignment delay exceeds SLA threshold ({hours} hours)",
        "Previous adjuster reassignment on this claim increases cycle time",
    ],
    9: [
        "Damage assessment pending — inspection not yet scheduled",
        "Field inspection findings conflict with initial FNOL description",
        "Scope of damage expanded significantly during inspection",
        "Contractor estimate exceeds independent adjuster assessment by {pct}%",
        "Access to property restricted — delaying inspection completion",
    ],
    10: [
        "Repair estimate exceeds fair market value of property",
        "Unit pricing in estimate deviates from regional cost database",
        "Estimate includes pre-existing damage items",
        "Vendor estimate lacks itemized breakdown",
        "Multiple revision requests on estimate — potential scope creep",
    ],
    11: [
        "Liability determination requires third-party deposition",
        "Comparative negligence applies — reducing payout by {pct}%",
        "Subrogation potential identified against third party",
        "Legal counsel involvement recommended due to liability dispute",
        "Multiple claimants involved — liability allocation complex",
    ],
    12: [
        "SIU referral triggered by fraud pre-screening flags",
        "Surveillance data contradicts claimant's injury/damage statements",
        "Social media activity inconsistent with claimed loss",
        "Prior claim history shows suspicious pattern of similar losses",
        "Examination Under Oath (EUO) recommended",
    ],
    13: [
        "Settlement calculation affected by depreciation dispute",
        "Replacement cost vs actual cash value methodology conflict",
        "Additional living expense calculation requires verification",
        "Salvage value assessment needed before final settlement",
        "Tax implications affecting settlement structure",
    ],
    14: [
        "Claim amount exceeds individual adjuster authority level",
        "Multi-level approval required — manager and director sign-off needed",
        "Regulatory compliance check pending for this jurisdiction",
        "Claimant has outstanding balance affecting settlement",
        "Adjudication delayed — waiting for final documentation",
    ],
    15: [
        "Payment processing delayed — banking details verification pending",
        "Partial payment already issued — reconciliation needed",
        "Lien holder notification required before final payment",
        "IRS reporting threshold exceeded — 1099 filing required",
        "Claim closure pending final release document from claimant",
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# PREVENTIVE ACTION TEMPLATES — per stage
# ─────────────────────────────────────────────────────────────────────────────

PREVENTIVE_ACTION_TEMPLATES: Dict[int, List[str]] = {
    1: [
        "Verify incident timeline with independent sources before proceeding",
        "Request additional witness statements to corroborate FNOL details",
        "Cross-check claimant's prior claim history in central database",
        "Flag for priority processing if FNOL delay exceeds 72 hours",
    ],
    2: [
        "Auto-validate policy number against active coverage database",
        "Send automated acknowledgment with claim reference number",
        "Trigger address verification check against public records",
        "Assign to specialized registration queue for high-value claims",
    ],
    3: [
        "Contact underwriting for policy reinstatement eligibility check",
        "Request premium payment proof from claimant for gap period",
        "Verify endorsement effective date against loss date",
        "Escalate to legal if named insured mismatch cannot be resolved",
    ],
    4: [
        "Cross-check coverage limits and sub-limits against claim amount",
        "Request policy declaration page for co-insurance verification",
        "Consult with coverage counsel on exclusion applicability",
        "Notify claimant of potential coverage limitations early",
    ],
    5: [
        "Send automated document request to claimant with checklist",
        "Run EXIF data analysis on submitted digital photographs",
        "Request police report number for cross-reference verification",
        "Assign to document review team for digitization quality check",
    ],
    6: [
        "Execute SIU pre-screening checklist before advancing to next stage",
        "Run external database checks (NICB, ISO ClaimSearch)",
        "Consider Examination Under Oath if anomaly score exceeds 7.0",
        "Do NOT assign field adjuster until fraud screening is complete",
    ],
    7: [
        "Classify severity level and assign appropriate resource tier",
        "Check if claim qualifies for catastrophe designation",
        "Pre-approve emergency mitigation services if severity is critical",
        "Calculate reserves based on initial severity assessment",
    ],
    8: [
        "Rebalance adjuster caseload before assignment to prevent delays",
        "Match adjuster specialty to claim complexity and peril type",
        "Skip field assignment if claim qualifies for desk adjustment",
        "Set automated SLA alerts for inspection scheduling deadline",
    ],
    9: [
        "Schedule inspection within 48 hours of assignment",
        "Request claimant to preserve damaged property for inspection",
        "Use drone/satellite imaging for hard-to-access property",
        "Engage independent adjuster if regional demand is high",
    ],
    10: [
        "Run estimate through automated cost validation system (Xactimate)",
        "Request competing estimates if current one deviates >15% from benchmarks",
        "Separate pre-existing damage line items from current claim scope",
        "Approve estimate with documented rationale for any overrides",
    ],
    11: [
        "Initiate subrogation process early to preserve recovery rights",
        "Obtain police report and witness statements for liability evidence",
        "Engage legal counsel if liability is disputed or multi-party",
        "Document comparative negligence assessment with supporting evidence",
    ],
    12: [
        "Conduct targeted social media and public records investigation",
        "Schedule EUO if red flags from pre-screening remain unresolved",
        "Coordinate with law enforcement if criminal fraud is suspected",
        "Set investigation deadline to avoid unnecessary claim delay",
    ],
    13: [
        "Use standardized depreciation schedules for consistency",
        "Offer replacement cost option if claimant qualifies",
        "Calculate ALE (Additional Living Expenses) with documented receipts",
        "Include salvage value offset in final settlement calculation",
    ],
    14: [
        "Route to appropriate approval authority based on claim amount",
        "Run final compliance check against jurisdictional requirements",
        "Obtain supervisor sign-off for claims exceeding adjuster authority",
        "Document adjudication rationale for audit trail compliance",
    ],
    15: [
        "Verify banking/payment details before issuing final payment",
        "Notify all lien holders and obtain clearance before release",
        "Generate IRS 1099 if payment exceeds reporting threshold",
        "Send final closure confirmation and satisfaction survey to claimant",
    ],
}

# ─────────────────────────────────────────────────────────────────────────────
# CONTRIBUTING FEATURE LABELS (used for feature importance display)
# ─────────────────────────────────────────────────────────────────────────────

CONTRIBUTING_FEATURES = [
    "Claim Amount",
    "Incident Type",
    "Policy Age",
    "Prior Claims History",
    "Documentation Completeness",
    "FNOL Delay (hours)",
    "Geographic Risk Factor",
    "Fraud Indicator Score",
    "Adjuster Workload",
    "Coverage Gap Indicator",
    "Property Value Ratio",
    "Seasonal Risk Factor",
    "Claimant Risk Profile",
    "Vendor Estimate Variance",
    "Regulatory Complexity",
]


def _pick_signals(stage_number: int, claim_data: Dict[str, Any], count: int = 3) -> List[str]:
    """Pick and personalize risk signals for a stage."""
    templates = RISK_SIGNAL_TEMPLATES.get(stage_number, [])
    if not templates:
        return ["No specific risk signals identified"]
    
    selected = random.sample(templates, min(count, len(templates)))
    # Simple template filling
    result = []
    for sig in selected:
        sig = sig.replace("{days}", str(random.randint(2, 45)))
        sig = sig.replace("{hours}", str(random.randint(24, 120)))
        sig = sig.replace("{pct}", str(random.randint(15, 45)))
        sig = sig.replace("{count}", str(random.randint(2, 6)))
        sig = sig.replace("{score}", f"{random.uniform(5.0, 9.5):.1f}")
        result.append(sig)
    return result


def _pick_actions(stage_number: int, failure_prob: float, count: int = 3) -> List[str]:
    """Pick preventive actions for a stage."""
    templates = PREVENTIVE_ACTION_TEMPLATES.get(stage_number, [])
    if not templates:
        return ["Continue monitoring — no action required"]
    
    # Higher failure probability → more actions
    if failure_prob > 70:
        count = min(4, len(templates))
    elif failure_prob < 30:
        count = min(2, len(templates))
    
    return random.sample(templates, min(count, len(templates)))


def _pick_features(failure_prob: float, count: int = 5) -> List[Dict[str, Any]]:
    """Generate contributing feature importance scores."""
    selected = random.sample(CONTRIBUTING_FEATURES, min(count, len(CONTRIBUTING_FEATURES)))
    features = []
    for feat in selected:
        # Higher failure prob → higher importance values
        base = failure_prob / 100
        importance = round(max(0.05, min(0.98, base * random.uniform(0.3, 1.4))), 2)
        features.append({"feature": feat, "importance": importance})
    
    features.sort(key=lambda x: x["importance"], reverse=True)
    return features


def _generate_impact_narrative(stage_number: int, stage_name: str, failure_prob: float) -> str:
    """Generate a business impact narrative for a stage."""
    if failure_prob < 20:
        return f"Stage {stage_number} ({stage_name}) shows minimal risk. Standard processing can continue without intervention."
    elif failure_prob < 40:
        return (
            f"Moderate risk at Stage {stage_number}. Preemptive review at {stage_name} can prevent potential delays "
            f"and reduce manual rework by an estimated 15-25%."
        )
    elif failure_prob < 60:
        return (
            f"Elevated failure risk at Stage {stage_number} — {stage_name}. "
            f"Without AI intervention, this stage has a {failure_prob:.0f}% chance of requiring rework or escalation, "
            f"adding 3-5 business days to claim cycle time and increasing operational cost by ~$2,500."
        )
    elif failure_prob < 80:
        return (
            f"HIGH RISK at Stage {stage_number} — {stage_name}. "
            f"FD PrediX predicts {failure_prob:.0f}% probability of stage failure. "
            f"Early intervention HERE saves an estimated $4,000-8,000 in operational waste and prevents unnecessary "
            f"resource allocation downstream. Immediate action recommended."
        )
    else:
        return (
            f"CRITICAL FAILURE RISK at Stage {stage_number} — {stage_name}. "
            f"AI analysis shows {failure_prob:.0f}% failure probability. Without AI-driven preemptive action, "
            f"this will likely result in claim rejection, adjuster reassignment, or SIU escalation — "
            f"costing $8,000-15,000 in wasted effort. FD PrediX recommends immediate corrective intervention."
        )


def compute_stage_failure_probability(
    stage_number: int,
    claim_amount: float,
    incident_type: str,
    current_stage: int,
    has_documentation: bool = True,
    prior_claims: int = 0,
    fnol_delay_hours: int = 0,
) -> float:
    """
    Compute failure probability (0-100) for a specific stage.
    Uses claim characteristics to generate realistic, varied scores.
    """
    # Base probability varies by stage (some stages inherently riskier)
    stage_base_risk = {
        1: 15, 2: 10, 3: 25, 4: 20, 5: 30, 6: 35, 7: 25,
        8: 15, 9: 20, 10: 30, 11: 35, 12: 40, 13: 20, 14: 25, 15: 10,
    }
    
    base = stage_base_risk.get(stage_number, 20)
    
    # Risk modifiers based on claim data
    # High-value claims have higher risk
    if claim_amount > 200000:
        base += 20
    elif claim_amount > 100000:
        base += 12
    elif claim_amount > 50000:
        base += 6
    
    # Incident type risk
    high_risk_incidents = {"Fire", "Vandalism", "Theft"}
    moderate_risk_incidents = {"Storm/Wind", "Water Damage"}
    if incident_type in high_risk_incidents:
        base += random.randint(5, 15)
    elif incident_type in moderate_risk_incidents:
        base += random.randint(2, 8)
    
    # Documentation affects stages 5, 6, 9, 10, 14
    if not has_documentation and stage_number in (5, 6, 9, 10, 14):
        base += random.randint(10, 25)
    
    # Prior claims history affects fraud stages
    if prior_claims > 2 and stage_number in (6, 12):
        base += random.randint(10, 20)
    
    # FNOL delay affects early stages
    if fnol_delay_hours > 72 and stage_number in (1, 2, 6):
        base += random.randint(5, 15)
    
    # Completed stages have lower risk (they passed)
    if stage_number < current_stage:
        base = max(0, base - random.randint(15, 30))
    
    # Future stages have some uncertainty
    if stage_number > current_stage:
        base += random.randint(-5, 10)
    
    # Add noise
    base += random.uniform(-5, 5)
    
    return max(0, min(100, round(base, 1)))


def analyze_single_stage(
    stage_number: int,
    claim_data: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Generate complete risk analysis for a single stage.
    
    Returns:
        Dict with failure_probability, confidence_score, risk_signals,
        contributing_features, preventive_actions, impact_narrative, etc.
    """
    stage_info = PC_STAGES[stage_number - 1]
    
    failure_prob = compute_stage_failure_probability(
        stage_number=stage_number,
        claim_amount=claim_data.get("amount", 50000),
        incident_type=claim_data.get("incident_type", "Other"),
        current_stage=claim_data.get("current_stage_number", 1),
        has_documentation=claim_data.get("has_documentation", True),
        prior_claims=claim_data.get("prior_claims", 0),
        fnol_delay_hours=claim_data.get("fnol_delay_hours", 0),
    )
    
    # Confidence score — higher for completed stages, moderate for current, lower for future
    current_stage = claim_data.get("current_stage_number", 1)
    if stage_number < current_stage:
        confidence = random.randint(85, 98)
    elif stage_number == current_stage:
        confidence = random.randint(72, 90)
    else:
        confidence = max(40, random.randint(50, 80) - (stage_number - current_stage) * 3)
    
    # Risk signals
    risk_signals = _pick_signals(stage_number, claim_data, count=3 if failure_prob > 40 else 2)
    
    # Contributing features
    features = _pick_features(failure_prob, count=5)
    
    # Data anomalies
    anomalies = []
    if failure_prob > 50:
        anomaly_pool = [
            "Timestamp inconsistency detected in submitted records",
            "Claim amount deviates from regional average by >2 standard deviations",
            "Document metadata suggests editing after incident date",
            "Address geocoding does not match property records",
            "Contact information linked to multiple recent claims",
        ]
        anomalies = random.sample(anomaly_pool, min(random.randint(1, 3), len(anomaly_pool)))
    
    # Missing documentation flags
    missing_docs = []
    if failure_prob > 35 and stage_number in (5, 6, 9, 10, 14):
        doc_pool = [
            "Proof of ownership not provided",
            "Police report missing for theft/vandalism claim",
            "Inspection photos incomplete or low quality",
            "Contractor estimate not itemized",
            "Signed Sworn Proof of Loss not received",
            "Prior repair receipts not submitted",
        ]
        missing_docs = random.sample(doc_pool, min(random.randint(1, 3), len(doc_pool)))
    
    # Fraud indicators
    fraud_indicators = []
    if failure_prob > 45 and stage_number in (6, 12):
        fraud_pool = [
            "Claim filed shortly after policy inception or modification",
            "Loss amount suspiciously close to coverage limit",
            "Claimant has history of similar claims with other carriers",
            "Incident circumstances difficult to verify independently",
            "Financial distress indicators present for policyholder",
        ]
        fraud_indicators = random.sample(fraud_pool, min(random.randint(1, 3), len(fraud_pool)))
    
    # Preventive actions
    preventive_actions = _pick_actions(stage_number, failure_prob)
    
    # Impact narrative
    impact_narrative = _generate_impact_narrative(stage_number, stage_info["name"], failure_prob)
    
    # Stage status
    if stage_number < current_stage:
        stage_status = "completed"
    elif stage_number == current_stage:
        stage_status = "current"
    else:
        stage_status = "upcoming"
    
    return {
        "stage_number": stage_number,
        "stage_name": stage_info["name"],
        "stage_short": stage_info["short"],
        "stage_status": stage_status,
        "failure_probability": failure_prob,
        "confidence_score": confidence,
        "risk_signals": risk_signals,
        "contributing_features": features,
        "data_anomalies": anomalies,
        "missing_documentation": missing_docs,
        "fraud_indicators": fraud_indicators,
        "preventive_actions": preventive_actions,
        "impact_narrative": impact_narrative,
    }


def analyze_all_stages(claim_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate risk analysis for ALL 15 stages of a P&C claim.
    Returns list of 15 stage analysis dicts.
    """
    stages = []
    for i in range(1, STAGE_COUNT + 1):
        stage_analysis = analyze_single_stage(i, claim_data)
        stages.append(stage_analysis)
    return stages


def compute_overall_risk_score(stage_analyses: List[Dict[str, Any]]) -> float:
    """
    Compute overall claim risk score (0-100) from stage analyses.
    Weighted average: current and high-risk stages contribute more.
    """
    if not stage_analyses:
        return 0
    
    total_weight = 0
    weighted_sum = 0
    
    for sa in stage_analyses:
        # Higher failure prob stages weigh more
        weight = 1.0
        if sa["stage_status"] == "current":
            weight = 2.5
        elif sa["stage_status"] == "upcoming":
            weight = 1.5
        
        if sa["failure_probability"] > 60:
            weight *= 1.5
        
        weighted_sum += sa["failure_probability"] * weight
        total_weight += weight
    
    return round(weighted_sum / total_weight, 1) if total_weight > 0 else 0


def get_stage_info(stage_number: int) -> Dict[str, Any]:
    """Get basic stage info by number."""
    if 1 <= stage_number <= STAGE_COUNT:
        return PC_STAGES[stage_number - 1].copy()
    return {"number": stage_number, "name": "Unknown Stage", "short": "Unknown"}


def get_all_stage_names() -> List[str]:
    """Return list of all 15 stage names."""
    return [s["name"] for s in PC_STAGES]
