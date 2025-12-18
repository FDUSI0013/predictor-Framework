"""
Domain-agnostic feature engineering from event logs with LLM integration.

Key principle: Only use information available at prediction time (prefix-only).

FIX: Added include_targets parameter to transform() for evaluation purposes.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from sklearn.preprocessing import LabelEncoder, StandardScaler
from dataclasses import dataclass
import logging

from .llm_engineer import LLMFeatureEngineer
from src.ingestion.schema_detector import SchemaMapping

logger = logging.getLogger(__name__)

@dataclass
class FeatureConfig:
    """Configuration for feature engineering."""
    include_temporal: bool = True
    include_sequence: bool = True
    include_cyclical: bool = True
    max_prefix_length: Optional[int] = None

class FeatureEngineer:
    """
    Extract features from event log prefixes.
    
    Combines:
    1. Domain-agnostic features (temporal, sequence, cyclical)
    2. LLM-generated domain-specific features (required)
    
    CRITICAL: All features are computed from the PREFIX ONLY.
    Never use information from future events in the same case.
    
    NOTE: Models are domain-specific. A model trained on loan applications
    should only be used for loan applications, not insurance claims.
    """
    
    def __init__(self, schema: SchemaMapping, config: FeatureConfig = None):
        self.schema = schema
        self.config = config or FeatureConfig()
        
        self.activity_encoder = LabelEncoder()
        self.resource_encoder = LabelEncoder()
        self.scaler = StandardScaler()
        
        self.reference_stats: Dict[str, Any] = {}
        self._numeric_cols: List[str] = []
        self._fitted = False
        
        # LLM Feature Engineer (required)
        self.llm_engineer = LLMFeatureEngineer(schema)
        
        # Store activity transition counts for next activity prediction
        self.activity_transitions: Dict[str, Dict[str, int]] = {}
    
    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Fit on training data and transform.
        
        This method:
        1. Fits encoders on training activities/resources
        2. Computes reference statistics for normalization
        3. Computes activity transitions for next activity prediction
        4. Fits LLM feature engineer (analyzes domain, generates features)
        5. Generates prefix features
        6. Fits scaler on numeric features
        """
        df = df.sort_values([self.schema.case_id, self.schema.timestamp])
        
        # Fit encoders
        self.activity_encoder.fit(
            df[self.schema.activity].fillna('__UNKNOWN__').astype(str)
        )
        
        if self.schema.resource and self.schema.resource in df.columns:
            self.resource_encoder.fit(
                df[self.schema.resource].fillna('__UNKNOWN__').astype(str)
            )
        
        # Compute reference statistics
        self._compute_reference_stats(df)
        
        # Compute activity transitions for next activity prediction
        self._compute_activity_transitions(df)
        
        # Fit LLM engineer BEFORE generating features
        self.llm_engineer.fit(df)
        
        # Mark as fitted so LLM features are included
        self._fitted = True
        
        # Generate features (always include targets for training)
        features = self._generate_all_features(df, include_targets=True)
        
        # Fit scaler on numeric columns
        self._numeric_cols = self._get_numeric_feature_cols(features)
        if self._numeric_cols:
            self.scaler.fit(features[self._numeric_cols])
            features[self._numeric_cols] = self.scaler.transform(features[self._numeric_cols])
        
        return features
    
    def transform(self, df: pd.DataFrame, include_targets: bool = False) -> pd.DataFrame:
        """
        Transform new data using fitted encoders and scaler.
        
        FIX: Added include_targets parameter for evaluation purposes.
        
        Args:
            df: Event log DataFrame to transform
            include_targets: If True, include target columns (remaining_time, etc.)
                           Use True for evaluation, False for prediction.
        """
        if not self._fitted:
            raise ValueError("Must call fit_transform() first")
        
        df = df.sort_values([self.schema.case_id, self.schema.timestamp])
        features = self._generate_all_features(df, include_targets=include_targets)
        
        if self._numeric_cols:
            # Only scale columns that exist
            cols_to_scale = [c for c in self._numeric_cols if c in features.columns]
            if cols_to_scale:
                features[cols_to_scale] = self.scaler.transform(features[cols_to_scale])
        
        return features
    
    def _compute_reference_stats(self, df: pd.DataFrame):
        """Compute statistics from training data."""
        case_col = self.schema.case_id
        ts_col = self.schema.timestamp
        
        case_stats = df.groupby(case_col).agg({
            ts_col: ['min', 'max', 'count']
        })
        case_stats.columns = ['start', 'end', 'n_events']
        case_stats['duration'] = (case_stats['end'] - case_stats['start']).dt.total_seconds()
        
        self.reference_stats = {
            'duration_median': case_stats['duration'].median(),
            'duration_std': case_stats['duration'].std(),
            'duration_mean': case_stats['duration'].mean(),
            'duration_q25': case_stats['duration'].quantile(0.25),
            'duration_q75': case_stats['duration'].quantile(0.75),
            'n_events_median': case_stats['n_events'].median(),
            'n_events_mean': case_stats['n_events'].mean(),
            'activity_frequencies': df[self.schema.activity].value_counts().to_dict(),
        }
    
    def _compute_activity_transitions(self, df: pd.DataFrame):
        """Compute activity transition probabilities for next activity prediction."""
        act_col = self.schema.activity
        case_col = self.schema.case_id
        
        self.activity_transitions = {}
        
        for case_id, case_df in df.groupby(case_col):
            activities = case_df[act_col].tolist()
            for i in range(len(activities) - 1):
                current = activities[i]
                next_act = activities[i + 1]
                
                if current not in self.activity_transitions:
                    self.activity_transitions[current] = {}
                
                if next_act not in self.activity_transitions[current]:
                    self.activity_transitions[current][next_act] = 0
                
                self.activity_transitions[current][next_act] += 1
    
    def get_next_activity_probabilities(self, current_activity: str) -> Dict[str, float]:
        """Get probability distribution over next activities."""
        if current_activity not in self.activity_transitions:
            # Return uniform over all activities
            n_activities = len(self.activity_encoder.classes_)
            return {act: 1.0/n_activities for act in self.activity_encoder.classes_}
        
        counts = self.activity_transitions[current_activity]
        total = sum(counts.values())
        return {act: count/total for act, count in counts.items()}
    
    def _generate_all_features(self, df: pd.DataFrame, include_targets: bool) -> pd.DataFrame:
        """Generate features for all prefixes of all cases."""
        features_list = []
        
        case_col = self.schema.case_id
        ts_col = self.schema.timestamp
        
        # Pre-group cases for efficiency
        case_groups = list(df.groupby(case_col))
        total_cases = len(case_groups)
        
        logger.info(f"Extracting features from {total_cases:,} cases...")
        
        for i, (case_id, case_df) in enumerate(case_groups):
            if (i + 1) % 1000 == 0 or i == 0:
                logger.info(f"  Processing case {i+1:,}/{total_cases:,} ({100*(i+1)/total_cases:.1f}%)")
            
            case_df = case_df.sort_values(ts_col).reset_index(drop=True)
            
            if include_targets:
                case_duration = (case_df[ts_col].iloc[-1] - case_df[ts_col].iloc[0]).total_seconds()
                total_events = len(case_df)
                final_activity = case_df[self.schema.activity].iloc[-1]
            else:
                case_duration = None
                total_events = None
                final_activity = None
            
            max_len = self.config.max_prefix_length or len(case_df)
            
            for prefix_len in range(1, min(len(case_df), max_len) + 1):
                prefix = case_df.iloc[:prefix_len]
                
                # Get next activity for training (if not last event)
                next_activity = None
                if include_targets and prefix_len < len(case_df):
                    next_activity = case_df[self.schema.activity].iloc[prefix_len]
                
                feat = self._extract_prefix_features(
                    prefix=prefix,
                    case_id=case_id,
                    include_targets=include_targets,
                    case_duration=case_duration,
                    total_events=total_events,
                    next_activity=next_activity
                )
                features_list.append(feat)
        
        logger.info(f"  Generated {len(features_list):,} feature samples")
        return pd.DataFrame(features_list)

    
    def _extract_prefix_features(
        self,
        prefix: pd.DataFrame,
        case_id: str,
        include_targets: bool,
        case_duration: Optional[float],
        total_events: Optional[int],
        next_activity: Optional[str]
    ) -> Dict[str, Any]:
        """
        Extract all features from a single prefix.
        
        CRITICAL: Only use information from the prefix, never from future events.
        """
        ts_col = self.schema.timestamp
        act_col = self.schema.activity
        
        timestamps = prefix[ts_col]
        activities = prefix[act_col].astype(str)
        
        n_events = len(prefix)
        elapsed = (timestamps.iloc[-1] - timestamps.iloc[0]).total_seconds()
        
        features = {
            'case_id': case_id,
            'prefix_length': n_events,
        }
        
        # Domain-agnostic features
        if self.config.include_temporal:
            features.update(self._temporal_features(timestamps, elapsed))
        
        if self.config.include_sequence:
            features.update(self._sequence_features(activities))
        
        if self.config.include_cyclical:
            features.update(self._cyclical_features(timestamps.iloc[-1]))
        
        # LLM-generated domain-specific features
        if self._fitted:
            llm_features = self.llm_engineer.transform(prefix, self.reference_stats)
            features.update(llm_features)
        
        # Training targets (only when include_targets is True)
        if include_targets and case_duration is not None:
            features['remaining_time'] = max(0, case_duration - elapsed)
            features['remaining_events'] = total_events - n_events
            features['is_complete'] = int(n_events == total_events)
            
            # Next activity target (encoded)
            if next_activity is not None:
                try:
                    features['next_activity'] = self.activity_encoder.transform([next_activity])[0]
                except ValueError:
                    features['next_activity'] = -1
            else:
                features['next_activity'] = -1  # Last event in case
        
        return features
    
    def _temporal_features(self, timestamps: pd.Series, elapsed: float) -> Dict[str, float]:
        """Extract temporal features from timestamps."""
        features = {'elapsed_time': elapsed}
        
        if len(timestamps) > 1:
            inter_event_times = timestamps.diff().dt.total_seconds().dropna()
            features['time_since_last'] = inter_event_times.iloc[-1]
            features['avg_inter_event_time'] = inter_event_times.mean()
            features['std_inter_event_time'] = inter_event_times.std() or 0
        else:
            features['time_since_last'] = 0
            features['avg_inter_event_time'] = 0
            features['std_inter_event_time'] = 0
        
        return features
    
    def _sequence_features(self, activities: pd.Series) -> Dict[str, Any]:
        """Extract sequence-based features."""
        try:
            current_act_encoded = self.activity_encoder.transform([activities.iloc[-1]])[0]
        except ValueError:
            current_act_encoded = -1
        
        activity_counts = activities.value_counts()
        
        return {
            'current_activity': current_act_encoded,
            'unique_activities': activities.nunique(),
            'activity_entropy': self._entropy(activities),
            'loop_count': len(activities) - activities.nunique(),
            'most_common_activity_count': activity_counts.iloc[0] if len(activity_counts) > 0 else 0,
        }
    
    def _cyclical_features(self, timestamp: pd.Timestamp) -> Dict[str, float]:
        """Cyclical encoding of time features."""
        hour = timestamp.hour
        day = timestamp.dayofweek
        
        return {
            'hour': hour,
            'hour_sin': np.sin(2 * np.pi * hour / 24),
            'hour_cos': np.cos(2 * np.pi * hour / 24),
            'day_of_week': day,
            'day_sin': np.sin(2 * np.pi * day / 7),
            'day_cos': np.cos(2 * np.pi * day / 7),
            'is_weekend': float(day >= 5),
        }
    
    @staticmethod
    def _entropy(series: pd.Series) -> float:
        probs = series.value_counts(normalize=True)
        return float(-np.sum(probs * np.log2(probs + 1e-10)))
    
    def _get_numeric_feature_cols(self, df: pd.DataFrame) -> List[str]:
        """Get list of numeric feature columns to scale."""
        exclude = ['case_id', 'remaining_time', 'remaining_events', 'is_complete', 'next_activity']
        numeric = df.select_dtypes(include=[np.number]).columns
        return [c for c in numeric if c not in exclude]
    
    def get_feature_names(self) -> List[str]:
        """Get list of feature names (excluding IDs and targets)."""
        exclude = ['case_id', 'remaining_time', 'remaining_events', 'is_complete', 'next_activity']
        return [c for c in self._numeric_cols if c not in exclude]
    
    def get_domain_analysis(self):
        """Get domain analysis from LLM engineer."""
        return self.llm_engineer.domain_analysis
    
    def get_llm_feature_descriptions(self) -> Dict[str, str]:
        """Get descriptions of LLM-generated features."""
        return self.llm_engineer.get_feature_descriptions()
