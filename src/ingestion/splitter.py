"""
Leakage-proof temporal train/test splitting.
"""
import pandas as pd
from typing import Tuple, Dict, Any
import logging

from config.settings import settings
from .schema_detector import SchemaMapping

logger = logging.getLogger(__name__)

class TemporalSplitter:
    """
    Split event logs temporally by case START time.
    
    IMPORTANT: We split by when cases START, not by event time.
    This ensures no case in the test set could have influenced training.
    The leakage validator checks the same criterion for consistency.
    """
    
    @staticmethod
    def split(
        df: pd.DataFrame,
        schema: SchemaMapping,
        train_ratio: float = None
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Split DataFrame into train and test sets."""
        train_ratio = train_ratio or settings.TRAIN_RATIO
        
        case_col = schema.case_id
        ts_col = schema.timestamp
        
        # Sort cases by their START time
        case_start_times = df.groupby(case_col)[ts_col].min().sort_values()
        n_train_cases = int(len(case_start_times) * train_ratio)
        
        if n_train_cases == 0 or n_train_cases == len(case_start_times):
            raise ValueError(f"Invalid split: {len(case_start_times)} cases with ratio {train_ratio}")
        
        # Get the cutoff time (start time of first test case)
        cutoff_time = case_start_times.iloc[n_train_cases]
        
        # Cases that started before cutoff go to train
        train_cases = set(case_start_times[case_start_times < cutoff_time].index)
        test_cases = set(case_start_times[case_start_times >= cutoff_time].index)
        
        train_df = df[df[case_col].isin(train_cases)].copy()
        test_df = df[df[case_col].isin(test_cases)].copy()
        
        logger.info(f"Split: {len(train_cases)} train cases, {len(test_cases)} test cases")
        logger.info(f"Cutoff time: {cutoff_time}")
        
        return train_df, test_df
    
    @staticmethod
    def get_split_info(
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        schema: SchemaMapping
    ) -> Dict[str, Any]:
        """Get information about the split."""
        return {
            'train_cases': train_df[schema.case_id].nunique(),
            'test_cases': test_df[schema.case_id].nunique(),
            'train_events': len(train_df),
            'test_events': len(test_df),
            'train_date_range': (
                train_df[schema.timestamp].min(),
                train_df[schema.timestamp].max()
            ),
            'test_date_range': (
                test_df[schema.timestamp].min(),
                test_df[schema.timestamp].max()
            ),
            'train_case_start_range': (
                train_df.groupby(schema.case_id)[schema.timestamp].min().min(),
                train_df.groupby(schema.case_id)[schema.timestamp].min().max()
            ),
            'test_case_start_range': (
                test_df.groupby(schema.case_id)[schema.timestamp].min().min(),
                test_df.groupby(schema.case_id)[schema.timestamp].min().max()
            ),
        }
