from pydantic import BaseModel, Field, field_validator
from typing import List, Dict, Optional, Any
from enum import Enum
from datetime import datetime

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class PredictionMethod(str, Enum):
    RULES = "rules"
    BLEND = "blend"
    ML = "ml"

class DataSufficiency(str, Enum):
    INSUFFICIENT = "insufficient"
    MINIMAL = "minimal"
    ADEQUATE = "adequate"
    HIGH = "high"

class EventInput(BaseModel):
    activity: str
    timestamp: datetime
    resource: Optional[str] = None
    attributes: Optional[Dict[str, Any]] = None
    
    @field_validator('activity')
    @classmethod
    def activity_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('activity cannot be empty')
        return v.strip()

class PredictionRequest(BaseModel):
    case_id: str
    events: List[EventInput]
    options: Optional[Dict[str, Any]] = None
    
    @field_validator('events')
    @classmethod
    def events_not_empty(cls, v):
        if not v:
            raise ValueError('events list cannot be empty')
        return v
    
    @field_validator('case_id')
    @classmethod
    def case_id_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('case_id cannot be empty')
        return v.strip()

class RemainingTimePrediction(BaseModel):
    estimate_seconds: float
    estimate_human: str
    ci_lower: float
    ci_upper: float
    confidence_level: float = 0.95

class NextActivityPrediction(BaseModel):
    predicted: str
    probability: float
    alternatives: List[Dict[str, Any]] = []

class OutcomePrediction(BaseModel):
    predicted: str
    probabilities: Dict[str, float]

class RiskScorePrediction(BaseModel):
    value: float = Field(ge=0, le=1)
    level: RiskLevel
    confidence: float

class UncertaintyInfo(BaseModel):
    confidence: float
    meets_threshold: bool
    threshold: float
    data_sufficiency: DataSufficiency
    model_agreement: float

class ExplanationFactor(BaseModel):
    feature: str
    value: Any
    impact: float
    direction: str
    explanation: str

class Explanation(BaseModel):
    summary: str
    top_factors: List[ExplanationFactor]
    applicable_rules: List[str] = []

class Recommendation(BaseModel):
    action: str
    priority: str
    reason: Optional[str] = None

class DomainInfo(BaseModel):
    domain: str
    process_description: str
    critical_activities: List[str]
    risk_indicators: List[str]

class PredictionResponse(BaseModel):
    request_id: str
    timestamp: datetime
    latency_ms: float
    case_id: str
    events_seen: int
    
    remaining_time: RemainingTimePrediction
    next_activity: NextActivityPrediction
    outcome: OutcomePrediction
    risk_score: RiskScorePrediction
    
    uncertainty: UncertaintyInfo
    explanation: Explanation
    recommendations: List[Recommendation]
    domain: DomainInfo
    
    metadata: Dict[str, Any]

class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    model_version: Optional[str]
    domain: Optional[str]
    uptime_seconds: float
