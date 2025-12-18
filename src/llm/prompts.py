"""
Prompt templates for LLM-powered domain analysis and feature generation.
"""

DOMAIN_ANALYSIS_SYSTEM = """You are an expert in process mining, business process analysis, and machine learning feature engineering. Your task is to analyze event log data and understand the business domain to suggest meaningful features for process failure prediction.

You must be precise, analytical, and focus on features that would genuinely help predict:
1. Remaining process time
2. Process outcome (success/failure)
3. Risk of delays or issues
4. Next likely activity
5. Anomalies and deviations

Always consider data leakage - features must only use information available at prediction time (the current prefix of events), never future information."""

DOMAIN_ANALYSIS_PROMPT = """Analyze this event log data and identify the business domain and process characteristics.

## Event Log Summary
- Total cases: {total_cases}
- Total events: {total_events}
- Unique activities: {unique_activities}
- Date range: {date_range}
- Average events per case: {avg_events_per_case:.1f}

## Activity Names (with frequencies)
{activity_list}

## Sample Attribute Names
{attribute_list}

## Sample Trace (first case)
{sample_trace}

## Your Task
Provide a JSON response with the following structure:
```json
{{
    "domain": "identified business domain (e.g., 'loan_processing', 'purchase_order', 'insurance_claims')",
    "process_description": "brief description of what this process does",
    "key_entities": ["list", "of", "key", "business", "entities"],
    "critical_activities": ["activities that indicate important process milestones"],
    "risk_indicators": ["activities or patterns that might indicate problems"],
    "success_indicators": ["activities or patterns that indicate successful completion"],
    "time_sensitive_activities": ["activities where delays matter most"],
    "likely_next_activities": {{"activity_name": ["likely", "followers"]}},
    "domain_specific_insights": [
        "insight 1 about this specific domain",
        "insight 2 about patterns you notice"
    ]
}}
```

Respond ONLY with the JSON, no additional text."""

FEATURE_GENERATION_SYSTEM = """You are an expert machine learning engineer specializing in feature engineering for process mining and predictive process monitoring.

Your task is to generate Python code for domain-specific features that will improve prediction accuracy for process failure prediction models.

CRITICAL RULES:
1. Features must ONLY use information available in the current prefix (events seen so far)
2. NEVER use future information (total case duration, final outcome, future activities)
3. Generated code must be safe, efficient, and follow pandas best practices
4. Features should be numeric (int or float) for ML models
5. Handle edge cases (empty values, missing data) gracefully
6. Use vectorized operations where possible for performance

The feature function signature must be:
```python
def extract_feature(prefix_df, schema, reference_stats):
    '''
    Args:
        prefix_df: DataFrame containing events seen so far (sorted by timestamp)
        schema: Dict with keys 'case_id', 'activity', 'timestamp', 'resource'
        reference_stats: Dict with training set statistics for normalization
    Returns:
        float: The computed feature value
    '''
```

ALLOWED IMPORTS (already available in namespace):
- pandas as pd
- numpy as np
- datetime module

DO NOT use any other imports. DO NOT use exec, eval, open, os, sys, or any file/network operations."""

FEATURE_GENERATION_PROMPT = """Generate domain-specific features for this process mining prediction task.

## Domain Analysis
{domain_analysis}

## Available Columns in Data
{columns}

## Reference Statistics Available
- duration_median: Median case duration from training
- duration_std: Standard deviation of case duration
- duration_mean: Mean case duration from training
- n_events_median: Median number of events per case
- n_events_mean: Mean number of events per case
- activity_frequencies: Dict of activity -> frequency

## Current Domain-Agnostic Features (DO NOT recreate these)
- elapsed_time, time_since_last, avg_inter_event_time, std_inter_event_time
- current_activity (encoded), unique_activities, activity_entropy
- loop_count, most_common_activity_count
- hour, hour_sin, hour_cos, day_of_week, day_sin, day_cos, is_weekend
- prefix_length

## Your Task
Generate {num_features} domain-specific features that would help predict:
1. Remaining time to completion
2. Probability of successful completion
3. Risk of delays or issues
4. Next likely activity

For each feature, provide:
1. Feature name (snake_case, descriptive)
2. Description of what it captures
3. Why it's useful for this domain
4. Python code to compute it

Respond with a JSON array:
```json
[
    {{
        "name": "feature_name",
        "description": "What this feature measures",
        "rationale": "Why this helps prediction in this domain",
        "code": "def extract_feature(prefix_df, schema, reference_stats):\\n    # implementation\\n    return float_value"
    }}
]
```

Generate features that are SPECIFIC to the {domain} domain, leveraging your understanding of how such processes work.
Respond ONLY with the JSON array, no additional text."""
