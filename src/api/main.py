"""
FastAPI application for serving predictions.

FIX: Added proper input validation, next activity prediction, improved error handling.
"""
import time
import uuid
from datetime import datetime
from typing import Optional
from contextlib import asynccontextmanager
import logging

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import (
    PredictionRequest, PredictionResponse, HealthResponse,
    RemainingTimePrediction, NextActivityPrediction, OutcomePrediction,
    RiskScorePrediction, UncertaintyInfo, Explanation, Recommendation,
    DomainInfo, RiskLevel, DataSufficiency, ExplanationFactor
)
from config.settings import settings

logger = logging.getLogger(__name__)

# Global state
app_state = {
    'model_loaded': False,
    'model_version': None,
    'start_time': None,
    'predictor': None,
    'feature_engineer': None,
    'explainer': None,
    'domain_analysis': None,
}

@asynccontextmanager
async def lifespan(app: FastAPI):
    app_state['start_time'] = time.time()
    logger.info("API server starting...")
    yield
    logger.info("API server shutting down...")

app = FastAPI(
    title="Process Failure Predictor API",
    description="Real-time process failure prediction with explainability and LLM-powered domain features",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
async def health_check():
    domain = None
    if app_state['domain_analysis']:
        domain = app_state['domain_analysis'].domain
    
    return HealthResponse(
        status="healthy",
        model_loaded=app_state['model_loaded'],
        model_version=app_state['model_version'],
        domain=domain,
        uptime_seconds=time.time() - app_state['start_time'] if app_state['start_time'] else 0
    )

@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    start_time = time.time()
    request_id = str(uuid.uuid4())[:8]
    
    if not app_state['model_loaded']:
        logger.error("Prediction requested but model not loaded")
        raise HTTPException(status_code=503, detail="Model not loaded. Please train or load a model first.")
    
    try:
        # FIX: Validate events before processing
        if not request.events:
            raise HTTPException(status_code=400, detail="Events list cannot be empty")
        
        events_df = _events_to_dataframe(request.case_id, request.events)
        
        # Validate DataFrame has required columns
        required_cols = ['case:concept:name', 'concept:name', 'time:timestamp']
        missing = [c for c in required_cols if c not in events_df.columns]
        if missing:
            raise HTTPException(status_code=400, detail=f"Missing required columns: {missing}")
        
        features = app_state['feature_engineer'].transform(events_df, include_targets=False)
        predictions = app_state['predictor'].predict(features)
        pred = predictions[0]
        
        # Generate explanation
        X = features[app_state['predictor'].feature_cols]
        explanation_data = app_state['explainer'].explain(X, pred)
        
        latency_ms = (time.time() - start_time) * 1000
        
        # Domain info
        domain_analysis = app_state['domain_analysis']
        domain_info = DomainInfo(
            domain=domain_analysis.domain if domain_analysis else "unknown",
            process_description=domain_analysis.process_description if domain_analysis else "",
            critical_activities=domain_analysis.critical_activities if domain_analysis else [],
            risk_indicators=domain_analysis.risk_indicators if domain_analysis else []
        )
        
        # FIX: Properly format next activity prediction
        next_act = pred.get('next_activity', {})
        next_activity = NextActivityPrediction(
            predicted=next_act.get('predicted', 'unknown'),
            probability=next_act.get('probability', 0.0),
            alternatives=next_act.get('alternatives', [])
        )
        
        # FIX: Properly format explanation factors
        top_factors = [
            ExplanationFactor(
                feature=f['feature'],
                value=f['value'],
                impact=f['impact'],
                direction=f['direction'],
                explanation=f['explanation']
            )
            for f in explanation_data['top_factors']
        ]
        
        logger.info(f"Prediction completed for case {request.case_id} in {latency_ms:.1f}ms")
        
        return PredictionResponse(
            request_id=request_id,
            timestamp=datetime.utcnow(),
            latency_ms=latency_ms,
            case_id=request.case_id,
            events_seen=len(request.events),
            remaining_time=RemainingTimePrediction(
                estimate_seconds=pred['remaining_time']['estimate_seconds'],
                estimate_human=pred['remaining_time']['estimate_human'],
                ci_lower=pred['remaining_time']['ci_lower'],
                ci_upper=pred['remaining_time']['ci_upper'],
            ),
            next_activity=next_activity,
            outcome=OutcomePrediction(
                predicted="complete" if pred['outcome']['complete'] > 0.5 else "incomplete",
                probabilities=pred['outcome'],
            ),
            risk_score=RiskScorePrediction(
                value=pred['risk_score']['value'],
                level=RiskLevel(pred['risk_score']['level']),
                confidence=pred['uncertainty']['confidence'],
            ),
            uncertainty=UncertaintyInfo(
                confidence=pred['uncertainty']['confidence'],
                meets_threshold=pred['uncertainty']['meets_threshold'],
                threshold=pred['uncertainty']['threshold'],
                data_sufficiency=DataSufficiency(pred['uncertainty']['data_sufficiency']),
                model_agreement=pred['uncertainty']['model_agreement'],
            ),
            explanation=Explanation(
                summary=explanation_data['summary'],
                top_factors=top_factors,
            ),
            recommendations=_generate_recommendations(pred),
            domain=domain_info,
            metadata={
                'method': pred['method'],
                'prefix_length': pred['prefix_length'],
                'model_version': app_state['model_version'],
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Prediction failed for case {request.case_id}")
        raise HTTPException(status_code=500, detail=str(e))

def _events_to_dataframe(case_id: str, events) -> pd.DataFrame:
    """Convert events to DataFrame. FIX: Added validation."""
    records = []
    for event in events:
        record = {
            'case:concept:name': case_id,
            'concept:name': event.activity,
            'time:timestamp': event.timestamp,
        }
        if event.resource:
            record['org:resource'] = event.resource
        if event.attributes:
            record.update(event.attributes)
        records.append(record)
    
    df = pd.DataFrame(records)
    
    # Ensure timestamp is datetime
    df['time:timestamp'] = pd.to_datetime(df['time:timestamp'])
    
    return df

def _generate_recommendations(pred: dict) -> list:
    recommendations = []
    risk_level = pred['risk_score']['level']
    
    if risk_level in ['CRITICAL', 'HIGH']:
        recommendations.append(Recommendation(
            action="Escalate to supervisor for immediate review",
            priority="HIGH",
            reason=f"Risk level is {risk_level}"
        ))
    
    if pred.get('loop_count', 0) >= 2:
        recommendations.append(Recommendation(
            action="Investigate root cause of repeated rework",
            priority="MEDIUM",
            reason="Multiple rework cycles detected"
        ))
    
    if not pred['uncertainty']['meets_threshold']:
        recommendations.append(Recommendation(
            action="Wait for more events before taking action",
            priority="LOW",
            reason="Prediction confidence below threshold"
        ))
    
    if not recommendations:
        recommendations.append(Recommendation(
            action="Continue normal processing",
            priority="LOW",
            reason="No immediate concerns identified"
        ))
    
    return recommendations

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)
