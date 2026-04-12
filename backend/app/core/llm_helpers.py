"""
Helper utilities for LLM integration.
"""
import asyncio
from typing import Optional, List

from app.core.llm_service import get_llm_service
from app.core.predictor import PredictionResult
from app.core.recommendations import RecommendationEngine, RecommendationContext
from app.core.xes_parser import Event
from app.database import get_domain_context


def run_async(coro):
    """Run async function synchronously."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(coro)


def enhance_prediction_with_llm(
    prediction: PredictionResult,
    events: List[Event],
    log_id: Optional[str] = None
) -> PredictionResult:
    """
    Enhance a prediction with LLM-generated explanations.
    
    Args:
        prediction: Base prediction result
        events: Event sequence
        log_id: Optional log ID to get domain context
        
    Returns:
        Enhanced prediction with LLM explanations
    """
    llm = get_llm_service()
    if not llm.enabled:
        return prediction
    
    # Get domain context if available
    domain_context = None
    if log_id:
        domain_data = get_domain_context(log_id)
        if domain_data:
            domain_context = domain_data.get('domain_type')
    
    # Generate explanation
    async def _generate():
        # Build explanation prompt directly
        current_activity = events[-1].activity if events else "Unknown"
        event_count = len(events)
        
        risk_text = "\n".join(f"  - {r}" for r in prediction.risk_factors) if prediction.risk_factors else "  None identified"
        top_features = prediction.feature_importance[:3]
        features_text = "\n".join(f"  - {name}: {imp:.2%}" for name, imp in top_features)
        domain_hint = f"\nProcess Domain: {domain_context}" if domain_context else ""
        
        remaining_time = prediction.expected_remaining_time_hours
        
        prompt = f"""You are explaining a process prediction to a business operator. Provide a clear, concise explanation in 2-3 sentences.

Current State:
- Current activity: {current_activity}
- Events completed: {event_count}
- Predicted next: {prediction.next_activity} ({prediction.next_activity_calibrated:.0%} confidence)
- Predicted outcome: {prediction.predicted_outcome} ({prediction.outcome_calibrated:.0%} probability)
- Estimated remaining time: {remaining_time:.1f} hours{domain_hint}

Top Contributing Factors:
{features_text}

Identified Risks:
{risk_text}

Provide a natural language explanation that:
1. States what will likely happen next and why
2. Mentions the key factor(s) driving this prediction
3. Highlights any significant risks if present

Be specific and actionable. Do NOT repeat the raw numbers - explain their meaning.
"""
        
        explanation = await llm.generate(
            prompt=prompt,
            task_type='prediction_explanation',
            max_tokens=300,
            temperature=0.7
        )
        
        # Generate risk narrative if risks exist
        risk_narrative = ""
        if prediction.risk_factors:
            risk_list = "\n".join(f"{i+1}. {r}" for i, r in enumerate(prediction.risk_factors))
            
            risk_prompt = f"""You are a process risk analyst. Analyze the following risks and provide actionable guidance.

Current State:
- Activity: {current_activity}
- Predicted outcome: {prediction.predicted_outcome} ({prediction.outcome_calibrated:.0%})
- Remaining time: {remaining_time:.1f} hours{domain_hint}

Identified Risks:
{risk_list}

Provide a brief risk assessment (2-3 sentences) that:
1. Prioritizes the most critical risk
2. Explains the potential impact
3. Suggests one concrete mitigation action

Be specific and actionable for an operator.
"""
            
            risk_narrative = await llm.generate(
                prompt=risk_prompt,
                task_type='prediction_explanation',
                max_tokens=250,
                temperature=0.7
            )
        
        return explanation or "", risk_narrative or ""
    
    try:
        explanation, risk_narrative = run_async(_generate())
        
        # Update prediction
        prediction.llm_explanation = explanation
        prediction.llm_risk_narrative = risk_narrative
        
    except Exception as e:
        print(f"Failed to enhance prediction with LLM: {e}")
    
    return prediction


async def enhance_prediction_with_llm_async(
    prediction: PredictionResult,
    events: List[Event],
    log_id: Optional[str] = None
) -> PredictionResult:
    """
    Async version: Enhance a prediction with LLM-generated explanations.
    
    Use this version when calling from async contexts (e.g., FastAPI endpoints).
    
    Args:
        prediction: Base prediction result
        events: Event sequence
        log_id: Optional log ID to get domain context
        
    Returns:
        Enhanced prediction with LLM explanations
    """
    llm = get_llm_service()
    if not llm.enabled:
        return prediction
    
    # Get domain context if available
    domain_context = None
    if log_id:
        domain_data = get_domain_context(log_id)
        if domain_data:
            domain_context = domain_data.get('domain_type')
    
    # Build explanation prompt
    current_activity = events[-1].activity if events else "Unknown"
    event_count = len(events)
    
    risk_text = "\n".join(f"  - {r}" for r in prediction.risk_factors) if prediction.risk_factors else "  None identified"
    top_features = prediction.feature_importance[:3]
    features_text = "\n".join(f"  - {name}: {imp:.2%}" for name, imp in top_features)
    domain_hint = f"\nProcess Domain: {domain_context}" if domain_context else ""
    
    remaining_time = prediction.expected_remaining_time_hours
    
    prompt = f"""You are explaining a process prediction to a business operator. Provide a clear, concise explanation in 2-3 sentences.

Current State:
- Current activity: {current_activity}
- Events completed: {event_count}
- Predicted next: {prediction.next_activity} ({prediction.next_activity_calibrated:.0%} confidence)
- Predicted outcome: {prediction.predicted_outcome} ({prediction.outcome_calibrated:.0%} probability)
- Estimated remaining time: {remaining_time:.1f} hours{domain_hint}

Top Contributing Factors:
{features_text}

Identified Risks:
{risk_text}

Provide a natural language explanation that:
1. States what will likely happen next and why
2. Mentions the key factor(s) driving this prediction
3. Highlights any significant risks if present

Be specific and actionable. Do NOT repeat the raw numbers - explain their meaning.
"""
    
    try:
        explanation = await llm.generate(
            prompt=prompt,
            task_type='prediction_explanation',
            max_tokens=300,
            temperature=0.7
        )
        
        # Generate risk narrative if risks exist
        risk_narrative = ""
        if prediction.risk_factors:
            risk_list = "\n".join(f"{i+1}. {r}" for i, r in enumerate(prediction.risk_factors))
            
            risk_prompt = f"""You are a process risk analyst. Analyze the following risks and provide actionable guidance.

Current State:
- Activity: {current_activity}
- Predicted outcome: {prediction.predicted_outcome} ({prediction.outcome_calibrated:.0%})
- Remaining time: {remaining_time:.1f} hours{domain_hint}

Identified Risks:
{risk_list}

Provide a brief risk assessment (2-3 sentences) that:
1. Prioritizes the most critical risk
2. Explains the potential impact
3. Suggests one concrete mitigation action

Be specific and actionable for an operator.
"""
            
            risk_narrative = await llm.generate(
                prompt=risk_prompt,
                task_type='prediction_explanation',
                max_tokens=250,
                temperature=0.7
            )
        
        # Update prediction
        prediction.llm_explanation = explanation or ""
        prediction.llm_risk_narrative = risk_narrative or ""
        
    except Exception as e:
        print(f"Failed to enhance prediction with LLM (async): {e}")
    
    return prediction


def generate_recommendations_sync(
    prediction: PredictionResult,
    current_activity: str,
    log_id: Optional[str] = None
) -> List[str]:
    """
    Generate recommendations synchronously.
    
    Args:
        prediction: Prediction result
        current_activity: Current activity name
        log_id: Optional log ID for domain context
        
    Returns:
        List of recommendations
    """
    # Get domain context
    domain_hint = None
    if log_id:
        domain_data = get_domain_context(log_id)
        if domain_data:
            domain_hint = domain_data.get('domain_type')
    
    # Create context
    context = RecommendationContext(
        current_activity=current_activity,
        predicted_next=prediction.next_activity,
        next_probability=prediction.next_activity_calibrated,
        predicted_outcome=prediction.predicted_outcome,
        outcome_probability=prediction.outcome_calibrated,
        remaining_time_hours=prediction.expected_remaining_time_hours,
        risk_factors=prediction.risk_factors,
        prefix_length=0,  # Not available here
        total_activities_seen=0  # Not available here
    )
    
    # Generate recommendations
    engine = RecommendationEngine()
    
    async def _generate():
        return await engine.generate_recommendations(context, domain_hint)
    
    try:
        return run_async(_generate())
    except Exception as e:
        print(f"Failed to generate recommendations: {e}")
        return []
