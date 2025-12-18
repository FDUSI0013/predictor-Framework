"""
Data quality validation for event logs.
"""
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Tuple, Optional
from datetime import datetime
import logging

from .schema_detector import SchemaMapping

logger = logging.getLogger(__name__)

@dataclass
class DataQualityReport:
    """Results of data quality validation."""
    total_cases: int = 0
    total_events: int = 0
    unique_activities: int = 0
    unique_resources: int = 0
    avg_events_per_case: float = 0.0
    date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None
    
    critical_issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    info: List[str] = field(default_factory=list)
    
    @property
    def is_valid(self) -> bool:
        return len(self.critical_issues) == 0

class DataValidator:
    """Validate data quality of event logs."""
    
    def validate(self, df: pd.DataFrame, schema: SchemaMapping) -> DataQualityReport:
        """Run all validation checks."""
        report = DataQualityReport()
        
        report.total_events = len(df)
        report.total_cases = df[schema.case_id].nunique()
        report.unique_activities = df[schema.activity].nunique()
        report.avg_events_per_case = report.total_events / max(report.total_cases, 1)
        
        if schema.resource and schema.resource in df.columns:
            report.unique_resources = df[schema.resource].nunique()
        
        ts_col = df[schema.timestamp]
        report.date_range = (ts_col.min(), ts_col.max())
        
        self._check_missing_values(df, schema, report)
        self._check_timestamps(df, schema, report)
        self._check_duplicates(df, schema, report)
        self._check_case_integrity(df, schema, report)
        
        logger.info(f"Validation complete: {len(report.critical_issues)} critical issues")
        return report
    
    def _check_missing_values(self, df: pd.DataFrame, schema: SchemaMapping, report: DataQualityReport):
        for attr, name in [('timestamp', schema.timestamp), ('case_id', schema.case_id), ('activity', schema.activity)]:
            missing = df[name].isna().sum()
            if missing > 0:
                report.critical_issues.append(f"Missing {attr}: {missing} ({missing/len(df)*100:.1f}%)")
    
    def _check_timestamps(self, df: pd.DataFrame, schema: SchemaMapping, report: DataQualityReport):
        ts = df[schema.timestamp]
        if ts.dt.tz is None:
            report.info.append("Timestamps are timezone-naive")
        
        now = pd.Timestamp.now(tz=ts.dt.tz) if ts.dt.tz else pd.Timestamp.now()
        future = (ts > now).sum()
        if future > 0:
            report.warnings.append(f"Future timestamps found: {future}")
    
    def _check_duplicates(self, df: pd.DataFrame, schema: SchemaMapping, report: DataQualityReport):
        dups = df.duplicated(subset=[schema.case_id, schema.activity, schema.timestamp]).sum()
        if dups > 0:
            report.warnings.append(f"Duplicate events: {dups}")
    
    def _check_case_integrity(self, df: pd.DataFrame, schema: SchemaMapping, report: DataQualityReport):
        case_sizes = df.groupby(schema.case_id).size()
        single_event = (case_sizes == 1).sum()
        if single_event > 0:
            report.info.append(f"Single-event cases: {single_event}")
