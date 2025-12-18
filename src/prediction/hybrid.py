"""
Hybrid prediction system for cold start handling.
Uses rules for short traces, blends rules+ML for medium, full ML for long.

FIX: Improved confidence interval calculation with statistical basis.
FIX: Added next activity prediction.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from enum import Enum
import logging

from config.settings import settings

logger = logging.getLogger(__name__)

class PredictionMethod(Enum):
    RULES = "rules"
    BLEND = "blend"
    ML = "ml"

class HybridPredictor:
    """
    Cold-start safe predictor.
    
    Strategy:
    - prefix_length < MIN_EVENTS_FOR_ML: Use rules only
    - MIN_EVENTS_FOR_ML <= prefix_length < FULL_ML_EVENTS: Blend rules + ML
    - prefix_length >= FULL_ML_EVENTS: Use ML only
    """
    
    def __init__(
        self,
        models: Dict[str, Any],
        feature_cols: List[str],
        reference_stats: Dict[str, Any],
        activity_encoder = None
    ):
        self.models = models
        self.feature_cols = feature_cols
        self.reference_stats = reference_stats
        self.activity_encoder = activity_encoder
        
        self.min_events_for_ml = settings.MIN_EVENTS_FOR_ML
        self.full_ml_events = settings.FULL_ML_EVENTS
        self.confidence_thresholds = settings.CONFIDENCE_THRESHOLDS
    
    def predict(self, features: pd.DataFrame) -> List[Dict[str, Any]]:
        """Generate predictions for all rows."""
        results = []
        
        for idx, row in features.iterrows():
            prefix_len = int(row['prefix_length']) if 'prefix_length' in row.index else 1
            method = self._get_method(prefix_len)
            
            # Get feature values for ML
            feature_values = {col: row[col] for col in self.feature_cols if col in row.index}
            X = pd.DataFrame([feature_values])
            
            remaining_time = self._predict_remaining_time(X, prefix_len, method)
            outcome = self._predict_outcome(X, method)
            next_activity = self._predict_next_activity(X, row, method)
            uncertainty = self._quantify_uncertainty(X, prefix_len)
            risk = self._calculate_risk(remaining_time, outcome, row)
            
            results.append({
                'case_id': row.get('case_id', 'unknown'),
                'prefix_length': prefix_len,
                'method': method.value,
                'remaining_time': remaining_time,
                'outcome': outcome,
                'next_activity': next_activity,
                'risk_score': risk,
                'uncertainty': uncertainty,
                'loop_count': row.get('loop_count', 0),
            })
        
        return results
    
    def _get_method(self, prefix_len: int) -> PredictionMethod:
        if prefix_len < self.min_events_for_ml:
            return PredictionMethod.RULES
        elif prefix_len < self.full_ml_events:
            return PredictionMethod.BLEND
        return PredictionMethod.ML
    
    def _predict_remaining_time(self, X: pd.DataFrame, prefix_len: int, method: PredictionMethod) -> Dict[str, Any]:
        """
        Predict remaining time with confidence interval.
        
        FIX: Improved CI calculation using reference stats for statistical basis.
        """
        duration_median = self.reference_stats.get('duration_median', 3600)
        duration_std = self.reference_stats.get('duration_std', duration_median * 0.5)
        duration_q25 = self.reference_stats.get('duration_q25', duration_median * 0.5)
        duration_q75 = self.reference_stats.get('duration_q75', duration_median * 1.5)
        
        if method == PredictionMethod.RULES:
            # Use median/2 as estimate for short traces
            estimate = duration_median / 2
            # CI based on IQR - wider for rules-based prediction
            ci_width = (duration_q75 - duration_q25) * 1.5
            
        elif method == PredictionMethod.BLEND:
            rule_estimate = duration_median / 2
            
            if 'remaining_time' in self.models:
                ml_estimate = float(self.models['remaining_time'].predict(X)[0])
            else:
                ml_estimate = rule_estimate
            
            # Weight increases linearly from 0 to 1 as we get more events
            ml_weight = (prefix_len - self.min_events_for_ml) / (self.full_ml_events - self.min_events_for_ml)
            estimate = (1 - ml_weight) * rule_estimate + ml_weight * ml_estimate
            
            # CI narrows as ML weight increases
            rule_ci = (duration_q75 - duration_q25) * 1.5
            ml_ci = duration_std * 1.96  # 95% CI assuming normal
            ci_width = (1 - ml_weight) * rule_ci + ml_weight * ml_ci
            
        else:  # ML
            if 'remaining_time' in self.models:
                estimate = float(self.models['remaining_time'].predict(X)[0])
            else:
                estimate = duration_median / 2
            
            # Use ensemble for CI if available
            if 'uncertainty_ensemble' in self.models:
                preds = [m.predict(X)[0] for m in self.models['uncertainty_ensemble']]
                ci_width = np.std(preds) * 1.96  # 95% CI
            else:
                ci_width = duration_std * 1.96
        
        estimate = max(0, estimate)
        ci_width = max(ci_width, estimate * 0.1)  # Minimum 10% CI
        
        return {
            'estimate_seconds': estimate,
            'estimate_human': self._format_duration(estimate),
            'ci_lower': max(0, estimate - ci_width),
            'ci_upper': estimate + ci_width,
            'confidence_level': 0.95
        }
    
    def _predict_outcome(self, X: pd.DataFrame, method: PredictionMethod) -> Dict[str, float]:
        if method == PredictionMethod.RULES:
            return {'complete': 0.7, 'incomplete': 0.3}
        
        if 'outcome' not in self.models:
            return {'complete': 0.5, 'incomplete': 0.5}
        
        proba = self.models['outcome'].predict_proba(X)[0]
        
        return {
            'incomplete': float(proba[0]) if len(proba) > 0 else 0.5,
            'complete': float(proba[1]) if len(proba) > 1 else 0.5
        }
    
    def _predict_next_activity(self, X: pd.DataFrame, row: pd.Series, method: PredictionMethod) -> Dict[str, Any]:
        """Predict next activity. FIX: New method."""
        if method == PredictionMethod.RULES or 'next_activity' not in self.models:
            # Return most frequent activity or "unknown"
            activity_freq = self.reference_stats.get('activity_frequencies', {})
            if activity_freq:
                most_common = max(activity_freq, key=activity_freq.get)
                total = sum(activity_freq.values())
                prob = activity_freq[most_common] / total
                return {
                    'predicted': most_common,
                    'probability': prob,
                    'alternatives': []
                }
            return {'predicted': 'unknown', 'probability': 0.0, 'alternatives': []}
        
        try:
            proba = self.models['next_activity'].predict_proba(X)[0]
            pred_idx = np.argmax(proba)
            
            # Decode activity name if encoder available
            if self.activity_encoder is not None:
                predicted = self.activity_encoder.inverse_transform([pred_idx])[0]
                
                # Get top 3 alternatives
                top_indices = np.argsort(proba)[-3:][::-1]
                alternatives = [
                    {
                        'activity': self.activity_encoder.inverse_transform([i])[0],
                        'probability': float(proba[i])
                    }
                    for i in top_indices[1:]  # Exclude the predicted one
                    if proba[i] > 0.05
                ]
            else:
                predicted = str(pred_idx)
                alternatives = []
            
            return {
                'predicted': predicted,
                'probability': float(proba[pred_idx]),
                'alternatives': alternatives
            }
        except Exception as e:
            logger.debug(f"Next activity prediction failed: {e}")
            return {'predicted': 'unknown', 'probability': 0.0, 'alternatives': []}
    
    def _quantify_uncertainty(self, X: pd.DataFrame, prefix_len: int) -> Dict[str, Any]:
        if 'uncertainty_ensemble' in self.models:
            preds = [m.predict(X)[0] for m in self.models['uncertainty_ensemble']]
            agreement = 1.0 / (1.0 + np.std(preds))
        else:
            agreement = 0.5
        
        base_confidence = min(1.0, prefix_len / self.full_ml_events)
        confidence = base_confidence * agreement
        
        threshold = self.confidence_thresholds.get(prefix_len, settings.DEFAULT_CONFIDENCE_THRESHOLD)
        
        if prefix_len <= 2:
            sufficiency = "insufficient"
        elif prefix_len <= 4:
            sufficiency = "minimal"
        elif prefix_len <= 6:
            sufficiency = "adequate"
        else:
            sufficiency = "high"
        
        return {
            'confidence': float(confidence),
            'meets_threshold': confidence >= threshold,
            'threshold': threshold,
            'data_sufficiency': sufficiency,
            'model_agreement': float(agreement)
        }
    
    def _calculate_risk(self, remaining_time: Dict, outcome: Dict, row: pd.Series) -> Dict[str, Any]:
        # Time risk based on elapsed time vs median
        elapsed = float(row.get('elapsed_time', 0)) if 'elapsed_time' in row.index else 0
        median_duration = self.reference_stats.get('duration_median', 3600)
        time_risk = min(1.0, elapsed / (median_duration + 1)) if median_duration > 0 else 0.5
        
        loop_risk = min(1.0, float(row.get('loop_count', 0)) * 0.15) if 'loop_count' in row.index else 0.0
        outcome_risk = 1 - outcome.get('complete', 0.5)
        
        risk_value = 0.35 * time_risk + 0.25 * loop_risk + 0.40 * outcome_risk
        risk_value = float(np.clip(risk_value, 0, 1))
        
        if risk_value > 0.75:
            level = "CRITICAL"
        elif risk_value > 0.5:
            level = "HIGH"
        elif risk_value > 0.3:
            level = "MEDIUM"
        else:
            level = "LOW"
        
        return {
            'value': risk_value,
            'level': level,
            'components': {
                'time_risk': float(time_risk),
                'loop_risk': float(loop_risk),
                'outcome_risk': float(outcome_risk)
            }
        }
    
    @staticmethod
    def _format_duration(seconds: float) -> str:
        if seconds < 60:
            return f"{seconds:.0f} seconds"
        elif seconds < 3600:
            return f"{seconds/60:.1f} minutes"
        elif seconds < 86400:
            return f"{seconds/3600:.1f} hours"
        else:
            return f"{seconds/86400:.1f} days"
