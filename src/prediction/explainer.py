"""
SHAP-based prediction explainability.

FIX: Fixed SHAP value alignment to use column names explicitly.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
import warnings
import logging

logger = logging.getLogger(__name__)

class PredictionExplainer:
    """Generate explanations for predictions using SHAP."""
    
    def __init__(self, model, feature_names: List[str]):
        self.model = model
        self.feature_names = feature_names
        self.shap_explainer = None
        self._shap_available = False
        
        self._try_init_shap()
    
    def _try_init_shap(self):
        try:
            import shap
            self.shap_explainer = shap.TreeExplainer(self.model)
            self._shap_available = True
            logger.info("SHAP explainer initialized successfully")
        except ImportError:
            warnings.warn("SHAP not available. Using feature importance fallback.")
            logger.warning("SHAP not installed, using feature importance fallback")
        except Exception as e:
            warnings.warn(f"Could not initialize SHAP: {e}")
            logger.warning(f"SHAP initialization failed: {e}")
    
    def explain(
        self,
        X: pd.DataFrame,
        prediction_result: Dict[str, Any],
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Generate explanation for a prediction.
        
        Args:
            X: Feature DataFrame (single row)
            prediction_result: Dict with prediction results (for context)
            top_k: Number of top factors to return
        """
        if self._shap_available:
            return self._explain_with_shap(X, prediction_result, top_k)
        else:
            return self._explain_with_importance(X, prediction_result, top_k)
    
    def _explain_with_shap(self, X: pd.DataFrame, prediction_result: Dict, top_k: int) -> Dict[str, Any]:
        import shap
        
        shap_values = self.shap_explainer.shap_values(X)
        
        if isinstance(shap_values, list):
            shap_values = shap_values[1]
        
        contributions = []
        for i, fname in enumerate(self.feature_names):
            # FIX: Use column name to get value, not index
            if fname in X.columns:
                fval = float(X[fname].iloc[0])
            else:
                fval = 0.0
                logger.warning(f"Feature '{fname}' not found in X columns")
            
            shap_val = shap_values[0][i] if i < len(shap_values[0]) else 0.0
            
            contributions.append({
                'feature': fname,
                'value': fval,
                'impact': float(shap_val),
                'direction': 'increases_risk' if shap_val > 0 else 'decreases_risk',
                'explanation': self._feature_explanation(fname, fval, shap_val)
            })
        
        contributions.sort(key=lambda x: abs(x['impact']), reverse=True)
        top_factors = contributions[:top_k]
        
        summary = self._generate_summary(top_factors, prediction_result)
        
        return {
            'summary': summary,
            'top_factors': top_factors,
            'applicable_rules': []
        }
    
    def _explain_with_importance(self, X: pd.DataFrame, prediction_result: Dict, top_k: int) -> Dict[str, Any]:
        if hasattr(self.model, 'feature_importances_'):
            importances = dict(zip(self.feature_names, self.model.feature_importances_))
        else:
            importances = {f: 1.0/len(self.feature_names) for f in self.feature_names}
        
        top_factors = []
        for fname, importance in sorted(importances.items(), key=lambda x: -x[1])[:top_k]:
            # FIX: Use column name to get value
            fval = float(X[fname].iloc[0]) if fname in X.columns else 0.0
            top_factors.append({
                'feature': fname,
                'value': fval,
                'impact': importance,
                'direction': 'contributes',
                'explanation': f"{fname} = {fval:.2f}"
            })
        
        summary = self._generate_summary(top_factors, prediction_result)
        
        return {
            'summary': summary,
            'top_factors': top_factors,
            'applicable_rules': []
        }
    
    def _feature_explanation(self, feature: str, value: float, impact: float) -> str:
        direction = "increases" if impact > 0 else "decreases"
        
        explanations = {
            'elapsed_time': f"Elapsed time: {value/3600:.1f} hours",
            'time_since_last': f"Time since last event: {value/3600:.1f} hours",
            'avg_inter_event_time': f"Average time between events: {value/3600:.1f} hours",
            'loop_count': f"{int(value)} rework cycles detected",
            'unique_activities': f"{int(value)} different activities so far",
            'activity_entropy': f"Activity diversity score: {value:.2f}",
            'is_weekend': "Event occurred on weekend" if value else "Event occurred on weekday",
            'prefix_length': f"{int(value)} events completed so far",
        }
        
        return explanations.get(feature, f"{feature} = {value:.2f} ({direction} risk)")
    
    def _generate_summary(self, top_factors: List[Dict], prediction_result: Dict) -> str:
        risk_data = prediction_result.get('risk_score', {})
        risk_level = risk_data.get('level', 'medium').lower() if isinstance(risk_data, dict) else 'medium'
        
        summary = f"This case has {risk_level} risk. "
        
        increasing = [f for f in top_factors if f['direction'] == 'increases_risk'][:2]
        decreasing = [f for f in top_factors if f['direction'] == 'decreases_risk'][:2]
        
        if increasing:
            factors = "; ".join([f['explanation'] for f in increasing])
            summary += f"Key risk factors: {factors}. "
        
        if decreasing:
            factors = "; ".join([f['explanation'] for f in decreasing])
            summary += f"Positive factors: {factors}."
        
        return summary
