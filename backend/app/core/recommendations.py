"""
LLM-powered recommendation generation using unified LLM service.
"""
import asyncio
import json
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from app.core.llm_service import get_llm_service


@dataclass
class RecommendationContext:
    """Context for generating recommendations."""
    current_activity: str
    predicted_next: str
    next_probability: float
    predicted_outcome: str
    outcome_probability: float
    remaining_time_hours: float
    risk_factors: List[str]
    prefix_length: int
    total_activities_seen: int


class RecommendationEngine:
    """
    Generates contextual recommendations using LLM service.
    
    Provides actionable suggestions based on prediction results.
    """
    
    def __init__(self):
        self.llm = get_llm_service()
        self.enabled = self.llm.enabled
    
    async def generate_recommendations(
        self,
        context: RecommendationContext,
        domain_hint: Optional[str] = None
    ) -> List[str]:
        """
        Generate actionable recommendations based on prediction context.
        
        Args:
            context: Prediction context
            domain_hint: Optional domain context for better recommendations
            
        Returns:
            List of recommendation strings
        """
        if not self.enabled:
            return self._generate_fallback_recommendations(context)
        
        try:
            return await self._call_llm(context, domain_hint)
        except Exception as e:
            print(f"LLM recommendation failed: {e}")
            return self._generate_fallback_recommendations(context)
    
    async def _call_llm(
        self,
        context: RecommendationContext,
        domain_hint: Optional[str] = None
    ) -> List[str]:
        """Call LLM to generate recommendations."""
        
        # Format risk factors
        risks_text = "\n".join(f"  - {r}" for r in context.risk_factors) if context.risk_factors else "  None identified"
        
        domain_context = f"\nProcess Domain: {domain_hint}" if domain_hint else ""
        
        prompt = f"""
You are a process optimization expert. Based on the following process state, provide 3-4 specific, actionable recommendations.

Current State:
- Current activity: {context.current_activity}
- Predicted next: {context.predicted_next} ({context.next_probability:.0%} confidence)
- Predicted outcome: {context.predicted_outcome} ({context.outcome_probability:.0%} probability)
- Estimated remaining time: {context.remaining_time_hours:.1f} hours
- Events completed: {context.prefix_length}{domain_context}

Identified Risks:
{risks_text}

Provide 3-4 specific recommendations that:
1. Address the identified risks (if any)
2. Optimize the process flow
3. Prevent potential failures
4. Are actionable by an operator RIGHT NOW

Format as a JSON array of strings. Each recommendation should be one clear sentence.
Example: ["Escalate to senior reviewer to prevent rejection", "Monitor idle time - case has been pending 3x longer than average"]

Return ONLY the JSON array, no other text.
"""
        
        response = await self.llm.generate(
            prompt=prompt,
            task_type='recommendation',
            max_tokens=400,
            temperature=0.8,
            use_cache=False  # Recommendations should be fresh
        )
        
        if not response:
            return self._generate_fallback_recommendations(context)
        
        try:
            # Parse JSON response
            recommendations = json.loads(response)
            if isinstance(recommendations, list) and all(isinstance(r, str) for r in recommendations):
                return recommendations[:4]  # Max 4 recommendations
        except json.JSONDecodeError:
            # If not valid JSON, try to extract lines
            lines = [line.strip() for line in response.split('\n') if line.strip()]
            # Remove JSON markers if present
            lines = [line.strip('[]"') for line in lines if not line.startswith('{') and not line.startswith('[')]
            if lines:
                return lines[:4]
        
        return self._generate_fallback_recommendations(context)
    
    def _generate_fallback_recommendations(
        self, 
        context: RecommendationContext
    ) -> List[str]:
        """Generate rule-based recommendations when LLM is unavailable."""
        recommendations = []
        
        # Low confidence next activity
        if context.next_probability < 0.5:
            recommendations.append(
                f"Low prediction confidence ({context.next_probability:.0%}) - verify process state before proceeding"
            )
        
        # High-risk factors
        if context.risk_factors:
            recommendations.append(
                f"Review identified risks: {context.risk_factors[0]}"
            )
        
        # Long remaining time
        if context.remaining_time_hours > 24:
            recommendations.append(
                f"Extended timeline expected ({context.remaining_time_hours:.0f}h) - consider expediting if urgent"
            )
        
        # Negative outcome predicted
        outcome_lower = context.predicted_outcome.lower()
        if any(neg in outcome_lower for neg in ['reject', 'fail', 'cancel', 'abort']):
            if context.outcome_probability > 0.6:
                recommendations.append(
                    f"High probability of {context.predicted_outcome} - review case for intervention opportunity"
                )
        
        # Default if no specific recommendations
        if not recommendations:
            recommendations.append(
                f"Process tracking normally - predicted {context.predicted_next} next"
            )
        
        return recommendations[:3]


# Global instance
_recommendation_engine: Optional[RecommendationEngine] = None


def get_recommendation_engine() -> RecommendationEngine:
    """Get or create the global recommendation engine."""
    global _recommendation_engine
    if _recommendation_engine is None:
        _recommendation_engine = RecommendationEngine()
    return _recommendation_engine


async def generate_recommendations(
    current_activity: str,
    predicted_next: str,
    next_probability: float,
    predicted_outcome: str,
    outcome_probability: float,
    remaining_time_hours: float,
    risk_factors: List[str],
    prefix_length: int = 1,
    domain_hint: Optional[str] = None
) -> List[str]:
    """
    Convenience function to generate recommendations.
    
    Returns list of 2-3 actionable recommendations.
    """
    engine = get_recommendation_engine()
    
    context = RecommendationContext(
        current_activity=current_activity,
        predicted_next=predicted_next,
        next_probability=next_probability,
        predicted_outcome=predicted_outcome,
        outcome_probability=outcome_probability,
        remaining_time_hours=remaining_time_hours,
        risk_factors=risk_factors,
        prefix_length=prefix_length,
        total_activities_seen=prefix_length
    )
    
    return await engine.generate_recommendations(context, domain_hint)
