"""
CRITICAL: Tests for data leakage prevention.
These tests MUST pass before any model training.

FIX: Updated to test case START time alignment between splitter and validator.
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.validation.leakage import LeakageValidator
from src.ingestion.splitter import TemporalSplitter
from src.ingestion.schema_detector import SchemaMapping

class TestLeakagePrevention:
    
    @pytest.fixture
    def sample_data(self):
        np.random.seed(42)
        cases = []
        base_time = datetime(2024, 1, 1)
        
        for i in range(100):
            case_start = base_time + timedelta(days=i)
            n_events = np.random.randint(3, 10)
            
            for j in range(n_events):
                cases.append({
                    'case:concept:name': f'case_{i}',
                    'concept:name': f'activity_{j % 5}',
                    'time:timestamp': case_start + timedelta(hours=j*2),
                })
        
        return pd.DataFrame(cases)
    
    @pytest.fixture
    def schema(self):
        return SchemaMapping()
    
    def test_temporal_split_no_overlap(self, sample_data, schema):
        """Test that splitter and validator agree on temporal split validity."""
        train_df, test_df = TemporalSplitter.split(sample_data, schema, 0.8)
        
        validator = LeakageValidator()
        assert validator.check_temporal_split(train_df, test_df, schema)
        assert validator.report.is_valid
    
    def test_temporal_split_uses_case_starts(self, sample_data, schema):
        """FIX: Test that split is based on case START times, not event times."""
        train_df, test_df = TemporalSplitter.split(sample_data, schema, 0.8)
        
        # Get case start times
        train_starts = train_df.groupby(schema.case_id)[schema.timestamp].min()
        test_starts = test_df.groupby(schema.case_id)[schema.timestamp].min()
        
        # All train case starts should be before all test case starts
        assert train_starts.max() < test_starts.min()
    
    def test_no_case_overlap(self, sample_data, schema):
        train_df, test_df = TemporalSplitter.split(sample_data, schema, 0.8)
        
        train_cases = set(train_df[schema.case_id])
        test_cases = set(test_df[schema.case_id])
        
        assert len(train_cases & test_cases) == 0
    
    def test_feature_auc_detection(self, sample_data, schema):
        features = pd.DataFrame({
            'normal_feature': np.random.randn(100),
            'leaky_feature': np.arange(100),
            'target': (np.arange(100) > 50).astype(int)
        })
        
        validator = LeakageValidator()
        suspicious = validator.check_feature_auc(features, 'target', threshold=0.95)
        
        assert 'leaky_feature' in suspicious
    
    def test_split_maintains_case_integrity(self, sample_data, schema):
        train_df, test_df = TemporalSplitter.split(sample_data, schema, 0.8)
        
        for case_id in sample_data[schema.case_id].unique():
            in_train = case_id in train_df[schema.case_id].values
            in_test = case_id in test_df[schema.case_id].values
            assert in_train != in_test


class TestColdStart:
    
    def test_short_prefix_uses_rules(self):
        from src.prediction.hybrid import HybridPredictor, PredictionMethod
        
        predictor = HybridPredictor(
            models={},
            feature_cols=[],
            reference_stats={'duration_median': 3600}
        )
        
        assert predictor._get_method(1) == PredictionMethod.RULES
        assert predictor._get_method(2) == PredictionMethod.RULES
    
    def test_medium_prefix_uses_blend(self):
        from src.prediction.hybrid import HybridPredictor, PredictionMethod
        
        predictor = HybridPredictor(
            models={},
            feature_cols=[],
            reference_stats={}
        )
        
        assert predictor._get_method(3) == PredictionMethod.BLEND
        assert predictor._get_method(5) == PredictionMethod.BLEND
    
    def test_long_prefix_uses_ml(self):
        from src.prediction.hybrid import HybridPredictor, PredictionMethod
        
        predictor = HybridPredictor(
            models={},
            feature_cols=[],
            reference_stats={}
        )
        
        assert predictor._get_method(6) == PredictionMethod.ML
        assert predictor._get_method(10) == PredictionMethod.ML


class TestFeatureEngineerTransform:
    """FIX: Tests for the include_targets parameter."""
    
    @pytest.fixture
    def sample_data(self):
        np.random.seed(42)
        cases = []
        base_time = datetime(2024, 1, 1)
        
        for i in range(20):
            case_start = base_time + timedelta(days=i)
            n_events = np.random.randint(3, 8)
            
            for j in range(n_events):
                cases.append({
                    'case:concept:name': f'case_{i}',
                    'concept:name': f'activity_{j % 5}',
                    'time:timestamp': case_start + timedelta(hours=j*2),
                })
        
        df = pd.DataFrame(cases)
        df['time:timestamp'] = pd.to_datetime(df['time:timestamp'])
        return df
    
    def test_transform_without_targets(self, sample_data, monkeypatch):
        """Test that transform without targets excludes target columns."""
        from src.features.engineer import FeatureEngineer
        from src.ingestion.schema_detector import SchemaMapping
        
        schema = SchemaMapping()
        engineer = FeatureEngineer(schema)
        
        # Mock LLM engineer to avoid API calls
        class MockLLMEngineer:
            domain_analysis = None
            generated_features = []
            _fitted = True
            def fit(self, df, **kwargs): return self
            def transform(self, prefix, stats): return {}
            def get_feature_descriptions(self): return {}
        
        engineer.llm_engineer = MockLLMEngineer()
        engineer._fitted = True
        engineer.activity_encoder.fit(sample_data['concept:name'])
        engineer._compute_reference_stats(sample_data)
        
        features = engineer._generate_all_features(sample_data, include_targets=False)
        
        assert 'remaining_time' not in features.columns
        assert 'is_complete' not in features.columns
        assert 'case_id' in features.columns
        assert 'prefix_length' in features.columns
    
    def test_transform_with_targets(self, sample_data, monkeypatch):
        """Test that transform with targets includes target columns."""
        from src.features.engineer import FeatureEngineer
        from src.ingestion.schema_detector import SchemaMapping
        
        schema = SchemaMapping()
        engineer = FeatureEngineer(schema)
        
        # Mock LLM engineer
        class MockLLMEngineer:
            domain_analysis = None
            generated_features = []
            _fitted = True
            def fit(self, df, **kwargs): return self
            def transform(self, prefix, stats): return {}
            def get_feature_descriptions(self): return {}
        
        engineer.llm_engineer = MockLLMEngineer()
        engineer._fitted = True
        engineer.activity_encoder.fit(sample_data['concept:name'])
        engineer._compute_reference_stats(sample_data)
        
        features = engineer._generate_all_features(sample_data, include_targets=True)
        
        assert 'remaining_time' in features.columns
        assert 'is_complete' in features.columns


class TestSchemaDetection:
    """Tests for schema detection."""
    
    def test_standard_xes_columns(self):
        from src.ingestion.schema_detector import SchemaDetector, SchemaMapping
        
        df = pd.DataFrame({
            'case:concept:name': ['c1', 'c1', 'c2'],
            'concept:name': ['A', 'B', 'A'],
            'time:timestamp': pd.date_range('2024-01-01', periods=3, freq='h'),
            'org:resource': ['user1', 'user2', 'user1'],
        })
        
        detector = SchemaDetector()
        schema = detector.detect(df)
        
        assert schema.case_id == 'case:concept:name'
        assert schema.activity == 'concept:name'
        assert schema.timestamp == 'time:timestamp'
        assert schema.resource == 'org:resource'
    
    def test_alternative_column_names(self):
        from src.ingestion.schema_detector import SchemaDetector
        
        df = pd.DataFrame({
            'case_id': ['c1', 'c1', 'c2'],
            'activity': ['A', 'B', 'A'],
            'timestamp': pd.date_range('2024-01-01', periods=3, freq='h'),
        })
        
        detector = SchemaDetector()
        schema = detector.detect(df)
        
        assert schema.case_id == 'case_id'
        assert schema.activity == 'activity'
        assert schema.timestamp == 'timestamp'


class TestDataValidation:
    """Tests for data quality validation."""
    
    def test_valid_data(self):
        from src.ingestion.validator import DataValidator
        from src.ingestion.schema_detector import SchemaMapping
        
        df = pd.DataFrame({
            'case:concept:name': ['c1', 'c1', 'c2', 'c2'],
            'concept:name': ['A', 'B', 'A', 'B'],
            'time:timestamp': pd.date_range('2024-01-01', periods=4, freq='h'),
        })
        
        schema = SchemaMapping()
        validator = DataValidator()
        report = validator.validate(df, schema)
        
        assert report.is_valid
        assert report.total_cases == 2
        assert report.total_events == 4
    
    def test_missing_values_critical(self):
        from src.ingestion.validator import DataValidator
        from src.ingestion.schema_detector import SchemaMapping
        
        df = pd.DataFrame({
            'case:concept:name': ['c1', None, 'c2', 'c2'],
            'concept:name': ['A', 'B', 'A', 'B'],
            'time:timestamp': pd.date_range('2024-01-01', periods=4, freq='h'),
        })
        
        schema = SchemaMapping()
        validator = DataValidator()
        report = validator.validate(df, schema)
        
        assert not report.is_valid
        assert any('case_id' in issue for issue in report.critical_issues)
