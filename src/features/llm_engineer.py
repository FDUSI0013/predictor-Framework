"""
Integration of LLM-generated features into the feature engineering pipeline.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass
import json
import hashlib
from pathlib import Path
import logging

from src.llm.client import AnthropicClient
from src.llm.domain_analyzer import DomainAnalyzer, DomainAnalysis
from src.llm.feature_generator import FeatureGenerator, GeneratedFeature
from src.llm.sandbox import FeatureSandbox, SandboxError
from src.ingestion.schema_detector import SchemaMapping
from config.settings import settings

logger = logging.getLogger(__name__)

class LLMFeatureEngineer:
    """
    LLM-powered domain-specific feature engineering.
    
    This component is REQUIRED for optimal prediction performance.
    It analyzes the business domain and generates tailored features.
    """
    
    def __init__(self, schema: SchemaMapping):
        self.schema = schema
        
        self.llm_client = AnthropicClient()
        self.domain_analyzer = DomainAnalyzer(self.llm_client)
        self.feature_generator = FeatureGenerator(self.llm_client)
        self.sandbox = FeatureSandbox()
        
        self.domain_analysis: Optional[DomainAnalysis] = None
        self.generated_features: List[GeneratedFeature] = []
        self.feature_extractors: Dict[str, Callable] = {}
        
        self._fitted = False
    
    def fit(self, df: pd.DataFrame, force_regenerate: bool = False) -> 'LLMFeatureEngineer':
        """
        Analyze domain and generate features from training data.
        
        Args:
            df: Training event log DataFrame
            force_regenerate: Force regeneration even if cache exists
        """
        cache_path = self._get_cache_path(df)
        
        if not force_regenerate and cache_path.exists():
            self._load_from_cache(cache_path)
            self._fitted = True
            return self
        
        logger.info("Analyzing domain with LLM...")
        self.domain_analysis = self.domain_analyzer.analyze(df, self.schema)
        logger.info(f"  Identified domain: {self.domain_analysis.domain}")
        logger.info(f"  Process: {self.domain_analysis.process_description[:100]}...")
        
        logger.info(f"Generating {settings.LLM_MAX_FEATURES_TO_GENERATE} domain-specific features...")
        self.generated_features = self.feature_generator.generate_features(
            df=df,
            schema=self.schema,
            domain_analysis=self.domain_analysis,
            num_features=settings.LLM_MAX_FEATURES_TO_GENERATE
        )
        
        logger.info(f"  Generated {len(self.generated_features)} valid features:")
        for feat in self.generated_features:
            logger.info(f"    - {feat.name}: {feat.description[:60]}...")
        
        self.feature_extractors = self.feature_generator.get_feature_extractors()
        self._save_to_cache(cache_path)
        
        self._fitted = True
        return self
    
    def transform(self, prefix_df: pd.DataFrame, reference_stats: Dict) -> Dict[str, float]:
        """
        Extract LLM-generated features from a prefix.
        
        Args:
            prefix_df: DataFrame with events seen so far
            reference_stats: Statistics from training data
            
        Returns:
            Dict of feature_name -> feature_value
        """
        if not self._fitted:
            raise ValueError("Must call fit() first")
        
        features = {}
        schema_dict = {
            'case_id': self.schema.case_id,
            'activity': self.schema.activity,
            'timestamp': self.schema.timestamp,
            'resource': self.schema.resource,
        }
        
        for name, extractor in self.feature_extractors.items():
            try:
                value = extractor(prefix_df, schema_dict, reference_stats)
                if isinstance(value, (int, float, np.number)) and np.isfinite(value):
                    features[f"llm_{name}"] = float(value)
                else:
                    features[f"llm_{name}"] = 0.0
            except Exception as e:
                logger.debug(f"Feature '{name}' extraction failed: {e}")
                features[f"llm_{name}"] = 0.0
        
        return features
    
    def get_feature_descriptions(self) -> Dict[str, str]:
        """Get descriptions of all LLM-generated features."""
        return {
            f"llm_{f.name}": f"{f.description} | Rationale: {f.rationale}"
            for f in self.generated_features
        }
    
    def _get_cache_path(self, df: pd.DataFrame) -> Path:
        cache_dir = Path(settings.LLM_CACHE_DIR)
        cache_dir.mkdir(exist_ok=True)
        
        # Use more unique hash to avoid collisions
        activities = sorted(df[self.schema.activity].unique().tolist())
        n_cases = df[self.schema.case_id].nunique()
        data_sig = f"{len(df)}:{n_cases}:{len(activities)}:{activities[:10]}"
        data_hash = hashlib.sha256(data_sig.encode()).hexdigest()[:16]
        
        return cache_dir / f"llm_features_{data_hash}.json"
    
    def _save_to_cache(self, path: Path):
        cache_data = {
            'domain_analysis': {
                'domain': self.domain_analysis.domain,
                'process_description': self.domain_analysis.process_description,
                'key_entities': self.domain_analysis.key_entities,
                'critical_activities': self.domain_analysis.critical_activities,
                'risk_indicators': self.domain_analysis.risk_indicators,
                'success_indicators': self.domain_analysis.success_indicators,
                'time_sensitive_activities': self.domain_analysis.time_sensitive_activities,
                'likely_next_activities': self.domain_analysis.likely_next_activities,
                'domain_specific_insights': self.domain_analysis.domain_specific_insights,
            },
            'features': [
                {
                    'name': f.name,
                    'description': f.description,
                    'rationale': f.rationale,
                    'code': f.code,
                }
                for f in self.generated_features
            ]
        }
        
        with open(path, 'w') as f:
            json.dump(cache_data, f, indent=2)
        logger.info(f"Saved LLM features to cache: {path}")
    
    def _load_from_cache(self, path: Path):
        logger.info(f"Loading LLM features from cache: {path}")
        
        with open(path) as f:
            cache_data = json.load(f)
        
        da = cache_data['domain_analysis']
        self.domain_analysis = DomainAnalysis(
            domain=da['domain'],
            process_description=da['process_description'],
            key_entities=da['key_entities'],
            critical_activities=da['critical_activities'],
            risk_indicators=da['risk_indicators'],
            success_indicators=da['success_indicators'],
            time_sensitive_activities=da['time_sensitive_activities'],
            likely_next_activities=da.get('likely_next_activities', {}),
            domain_specific_insights=da['domain_specific_insights'],
        )
        
        self.generated_features = []
        self.feature_extractors = {}
        
        for feat_data in cache_data['features']:
            feature = GeneratedFeature(
                name=feat_data['name'],
                description=feat_data['description'],
                rationale=feat_data['rationale'],
                code=feat_data['code'],
            )
            
            try:
                extractor = self.sandbox.compile_feature(feat_data['code'], feature.name)
                feature.extractor = extractor
                feature.is_valid = True
                self.generated_features.append(feature)
                self.feature_extractors[feature.name] = extractor
            except SandboxError as e:
                logger.warning(f"Could not recompile feature '{feature.name}': {e}")
        
        logger.info(f"  Loaded {len(self.generated_features)} features for domain: {self.domain_analysis.domain}")
