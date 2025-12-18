"""
CRITICAL: Data leakage detection and prevention.
This module prevents the #1 cause of invalid ML models in process mining.

FIX: Aligned temporal split validation with splitter logic (uses case START times).
"""
import pandas as pd
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from sklearn.metrics import roc_auc_score
import logging

from config.settings import settings
from src.ingestion.schema_detector import SchemaMapping

logger = logging.getLogger(__name__)

@dataclass
class LeakageCheckResult:
    check_name: str
    passed: bool
    severity: str  # "CRITICAL", "HIGH", "MEDIUM", "LOW"
    message: str
    details: Optional[Dict] = None

@dataclass
class LeakageReport:
    checks: List[LeakageCheckResult] = field(default_factory=list)
    
    @property
    def is_valid(self) -> bool:
        critical = [c for c in self.checks if not c.passed and c.severity == "CRITICAL"]
        return len(critical) == 0
    
    @property
    def passed_checks(self) -> List[LeakageCheckResult]:
        return [c for c in self.checks if c.passed]
    
    @property
    def failed_checks(self) -> List[LeakageCheckResult]:
        return [c for c in self.checks if not c.passed]

class LeakageValidator:
    """
    Comprehensive data leakage detection.
    
    Checks for:
    1. Temporal leakage (train/test time overlap) - FIXED: Uses case START times
    2. Case leakage (same cases in train and test)
    3. Feature leakage (features with impossibly high AUC)
    4. Prefix leakage (future info in prefix features)
    """
    
    def __init__(self):
        self.report = LeakageReport()
    
    def validate_all(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        schema: SchemaMapping,
        features_df: Optional[pd.DataFrame] = None,
        target_col: Optional[str] = None
    ) -> LeakageReport:
        """Run all leakage checks."""
        self.report = LeakageReport()
        
        self.check_temporal_split(train_df, test_df, schema)
        self.check_case_overlap(train_df, test_df, schema)
        
        if features_df is not None and target_col is not None:
            self.check_feature_auc(features_df, target_col)
        
        return self.report
    
    def check_temporal_split(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        schema: SchemaMapping
    ) -> bool:
        """
        CRITICAL: Verify no temporal overlap between train and test.
        
        FIX: Now uses case START times to match the splitter logic.
        This ensures consistency - we split by when cases START,
        so we validate by when cases START.
        """
        ts_col = schema.timestamp
        case_col = schema.case_id
        
        # Get case START times (not end times)
        train_case_starts = train_df.groupby(case_col)[ts_col].min()
        test_case_starts = test_df.groupby(case_col)[ts_col].min()
        
        # The latest case START in train should be before earliest case START in test
        train_latest_start = train_case_starts.max()
        test_earliest_start = test_case_starts.min()
        
        passed = train_latest_start < test_earliest_start
        
        self.report.checks.append(LeakageCheckResult(
            check_name="temporal_split",
            passed=passed,
            severity="CRITICAL",
            message=f"Train latest case start: {train_latest_start}, Test earliest case start: {test_earliest_start}" if passed 
                    else f"OVERLAP! Train latest start {train_latest_start} >= Test earliest start {test_earliest_start}",
            details={
                'train_latest_case_start': str(train_latest_start),
                'test_earliest_case_start': str(test_earliest_start),
                'gap': str(test_earliest_start - train_latest_start) if passed else None
            }
        ))
        
        if not passed:
            logger.error(f"Temporal leakage detected! Train ends {train_latest_start}, Test starts {test_earliest_start}")
        
        return passed
    
    def check_case_overlap(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        schema: SchemaMapping
    ) -> bool:
        """CRITICAL: Verify no cases appear in both train and test."""
        case_col = schema.case_id
        
        train_cases = set(train_df[case_col].unique())
        test_cases = set(test_df[case_col].unique())
        overlap = train_cases & test_cases
        
        passed = len(overlap) == 0
        
        self.report.checks.append(LeakageCheckResult(
            check_name="case_overlap",
            passed=passed,
            severity="CRITICAL",
            message=f"No case overlap" if passed else f"{len(overlap)} cases in both sets!",
            details={
                'overlap_count': len(overlap),
                'overlap_examples': list(overlap)[:5] if overlap else []
            }
        ))
        
        if not passed:
            logger.error(f"Case overlap detected: {len(overlap)} cases in both train and test")
        
        return passed
    
    def check_feature_auc(
        self,
        features_df: pd.DataFrame,
        target_col: str,
        threshold: float = None
    ) -> List[str]:
        """HIGH: Detect features with suspiciously high predictive power."""
        threshold = threshold or settings.LEAKAGE_AUC_THRESHOLD
        suspicious = []
        
        if target_col not in features_df.columns:
            return suspicious
        
        y = features_df[target_col]
        if y.nunique() != 2:
            return suspicious
        
        numeric_cols = features_df.select_dtypes(include=[np.number]).columns
        feature_cols = [c for c in numeric_cols if c != target_col]
        
        for col in feature_cols:
            try:
                X_col = features_df[col]
                mask = ~(X_col.isna() | y.isna())
                
                if mask.sum() < 100:
                    continue
                
                auc = roc_auc_score(y[mask], X_col[mask])
                auc = max(auc, 1 - auc)
                
                if auc > threshold:
                    suspicious.append(col)
                    self.report.checks.append(LeakageCheckResult(
                        check_name=f"feature_auc_{col}",
                        passed=False,
                        severity="CRITICAL" if auc > 0.99 else "HIGH",
                        message=f"Feature '{col}' has AUC={auc:.4f} (threshold: {threshold})",
                        details={'feature': col, 'auc': auc}
                    ))
                    logger.warning(f"Suspicious feature '{col}' with AUC={auc:.4f}")
            except Exception as e:
                logger.debug(f"Could not compute AUC for {col}: {e}")
                continue
        
        if not suspicious:
            self.report.checks.append(LeakageCheckResult(
                check_name="feature_auc",
                passed=True,
                severity="HIGH",
                message=f"No features exceed AUC threshold ({threshold})"
            ))
        
        return suspicious
    
    def check_prefix_isolation(
        self,
        features_df: pd.DataFrame,
        case_col: str,
        suspicious_cols: List[str] = None
    ) -> bool:
        """CRITICAL: Verify prefix features don't contain future info."""
        if suspicious_cols is None:
            suspicious_cols = [
                'total_events', 'case_duration', 'total_duration',
                'final_activity', 'outcome', 'remaining_time_actual'
            ]
        
        found_leakage = []
        
        for col in suspicious_cols:
            if col not in features_df.columns:
                continue
            
            variance_per_case = features_df.groupby(case_col)[col].var()
            constant_ratio = (variance_per_case == 0).mean()
            
            if constant_ratio > 0.9:
                found_leakage.append(col)
                self.report.checks.append(LeakageCheckResult(
                    check_name=f"prefix_isolation_{col}",
                    passed=False,
                    severity="CRITICAL",
                    message=f"Feature '{col}' is constant across prefixes (likely case-level leakage)",
                    details={'feature': col, 'constant_ratio': constant_ratio}
                ))
                logger.error(f"Prefix isolation violation: '{col}' is constant within cases")
        
        if not found_leakage:
            self.report.checks.append(LeakageCheckResult(
                check_name="prefix_isolation",
                passed=True,
                severity="CRITICAL",
                message="No prefix isolation violations detected"
            ))
        
        return len(found_leakage) == 0
