"""
LLM-powered domain analysis for understanding business processes.
"""
import pandas as pd
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
import logging

from .client import AnthropicClient
from .prompts import DOMAIN_ANALYSIS_SYSTEM, DOMAIN_ANALYSIS_PROMPT
from src.ingestion.schema_detector import SchemaMapping

logger = logging.getLogger(__name__)

@dataclass
class DomainAnalysis:
    """Results of domain analysis."""
    domain: str
    process_description: str
    key_entities: List[str]
    critical_activities: List[str]
    risk_indicators: List[str]
    success_indicators: List[str]
    time_sensitive_activities: List[str]
    likely_next_activities: Dict[str, List[str]] = field(default_factory=dict)
    domain_specific_insights: List[str] = field(default_factory=list)
    raw_response: Dict = field(default_factory=dict)

class DomainAnalyzer:
    """
    Analyze event log data to understand the business domain using LLM.
    """
    
    def __init__(self, llm_client: AnthropicClient = None):
        self.llm_client = llm_client or AnthropicClient()
        self._analysis_cache: Dict[str, DomainAnalysis] = {}
    
    def analyze(
        self, 
        df: pd.DataFrame, 
        schema: SchemaMapping,
        force_refresh: bool = False
    ) -> DomainAnalysis:
        """Analyze the event log to understand the domain."""
        cache_key = self._get_cache_key(df, schema)
        
        if not force_refresh and cache_key in self._analysis_cache:
            logger.debug("Returning cached domain analysis")
            return self._analysis_cache[cache_key]
        
        summary = self._prepare_summary(df, schema)
        prompt = DOMAIN_ANALYSIS_PROMPT.format(**summary)
        
        logger.info("Analyzing domain with LLM...")
        response = self.llm_client.generate_json(
            prompt=prompt,
            system=DOMAIN_ANALYSIS_SYSTEM
        )
        
        analysis = DomainAnalysis(
            domain=response.get('domain', 'unknown'),
            process_description=response.get('process_description', ''),
            key_entities=response.get('key_entities', []),
            critical_activities=response.get('critical_activities', []),
            risk_indicators=response.get('risk_indicators', []),
            success_indicators=response.get('success_indicators', []),
            time_sensitive_activities=response.get('time_sensitive_activities', []),
            likely_next_activities=response.get('likely_next_activities', {}),
            domain_specific_insights=response.get('domain_specific_insights', []),
            raw_response=response
        )
        
        self._analysis_cache[cache_key] = analysis
        logger.info(f"Domain identified: {analysis.domain}")
        return analysis
    
    def _prepare_summary(self, df: pd.DataFrame, schema: SchemaMapping) -> Dict[str, Any]:
        """Prepare event log summary for LLM prompt."""
        total_cases = df[schema.case_id].nunique()
        total_events = len(df)
        unique_activities = df[schema.activity].nunique()
        
        activity_freq = df[schema.activity].value_counts()
        activity_list = "\n".join([
            f"- {act}: {count} ({count/total_events*100:.1f}%)"
            for act, count in activity_freq.head(20).items()
        ])
        
        exclude_cols = [schema.case_id, schema.activity, schema.timestamp]
        if schema.resource:
            exclude_cols.append(schema.resource)
        
        other_attrs = [c for c in df.columns if c not in exclude_cols]
        attribute_list = ", ".join(other_attrs[:20]) if other_attrs else "None"
        
        first_case = df[schema.case_id].iloc[0]
        sample_trace_df = df[df[schema.case_id] == first_case].head(10)
        sample_trace = "\n".join([
            f"  {i+1}. {row[schema.activity]} ({row[schema.timestamp]})"
            for i, (_, row) in enumerate(sample_trace_df.iterrows())
        ])
        
        date_range = f"{df[schema.timestamp].min()} to {df[schema.timestamp].max()}"
        
        return {
            'total_cases': total_cases,
            'total_events': total_events,
            'unique_activities': unique_activities,
            'date_range': date_range,
            'avg_events_per_case': total_events / total_cases,
            'activity_list': activity_list,
            'attribute_list': attribute_list,
            'sample_trace': sample_trace,
        }
    
    def _get_cache_key(self, df: pd.DataFrame, schema: SchemaMapping) -> str:
        activities = sorted(df[schema.activity].unique().tolist())
        return f"{len(df)}:{df[schema.case_id].nunique()}:{hash(tuple(activities[:10]))}"
