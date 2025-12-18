"""
Auto-detect XES schema mappings from DataFrame columns.
"""
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)

@dataclass
class SchemaMapping:
    """Mapping from XES columns to standard names."""
    case_id: str = 'case:concept:name'
    activity: str = 'concept:name'
    timestamp: str = 'time:timestamp'
    resource: Optional[str] = 'org:resource'
    lifecycle: Optional[str] = 'lifecycle:transition'
    extra_attributes: List[str] = field(default_factory=list)

class SchemaDetector:
    """Auto-detect column mappings from XES standard extensions."""
    
    PATTERNS = {
        'case_id': ['case:concept:name', 'case_id', 'caseid', 'case'],
        'activity': ['concept:name', 'activity', 'event', 'action'],
        'timestamp': ['time:timestamp', 'timestamp', 'time', 'datetime'],
        'resource': ['org:resource', 'resource', 'user', 'actor'],
        'lifecycle': ['lifecycle:transition', 'lifecycle', 'status'],
    }
    
    def detect(self, df: pd.DataFrame) -> SchemaMapping:
        """Detect schema from DataFrame columns."""
        schema = SchemaMapping()
        columns_lower = {c.lower(): c for c in df.columns}
        matched = set()
        
        for attr, patterns in self.PATTERNS.items():
            for pattern in patterns:
                if pattern.lower() in columns_lower:
                    actual_col = columns_lower[pattern.lower()]
                    setattr(schema, attr, actual_col)
                    matched.add(actual_col)
                    logger.debug(f"Detected {attr}: {actual_col}")
                    break
        
        schema.extra_attributes = [c for c in df.columns if c not in matched]
        return schema
    
    def validate_schema(self, df: pd.DataFrame, schema: SchemaMapping) -> List[str]:
        """Validate that required columns exist."""
        issues = []
        for attr in ['case_id', 'activity', 'timestamp']:
            col = getattr(schema, attr)
            if col not in df.columns:
                issues.append(f"Required column '{attr}' not found (expected: {col})")
        return issues
