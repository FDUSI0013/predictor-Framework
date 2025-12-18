#!/usr/bin/env python
"""
Training script for Process Failure Predictor.

Usage:
    python scripts/train.py --input data/BPI_2017.xes --output models/

FIX: Uses include_targets=True for test evaluation.
"""
import argparse
import json
from pathlib import Path
import sys
import logging

sys.path.insert(0, str(Path(__file__).parent.parent))

import joblib

from src.ingestion.xes_parser import XESParser
from src.ingestion.schema_detector import SchemaDetector
from src.ingestion.validator import DataValidator
from src.ingestion.splitter import TemporalSplitter
from src.validation.leakage import LeakageValidator
from src.features.engineer import FeatureEngineer
from src.training.trainer import ModelTrainer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description='Train Process Failure Predictor')
    parser.add_argument('--input', type=str, required=True, help='Path to XES file')
    parser.add_argument('--output', type=str, default='models/', help='Output directory')
    parser.add_argument('--train-ratio', type=float, default=0.9, help='Train ratio')
    parser.add_argument('--force-regenerate', action='store_true', help='Force LLM feature regeneration')
    
    args = parser.parse_args()
    
    output_dir = Path(args.output)
    output_dir.mkdir(exist_ok=True)
    
    print("=" * 60)
    print("PROCESS FAILURE PREDICTOR - TRAINING")
    print("=" * 60)
    
    # 1. Parse XES
    print("\n[1/7] Parsing XES file...")
    xes_parser = XESParser()
    df = xes_parser.parse(args.input)
    print(f"  Loaded {len(df):,} events")
    
    # 2. Detect schema
    print("\n[2/7] Detecting schema...")
    schema_detector = SchemaDetector()
    schema = schema_detector.detect(df)
    print(f"  Case ID: {schema.case_id}")
    print(f"  Activity: {schema.activity}")
    print(f"  Timestamp: {schema.timestamp}")
    
    # 3. Validate data
    print("\n[3/7] Validating data quality...")
    validator = DataValidator()
    quality_report = validator.validate(df, schema)
    print(f"  Cases: {quality_report.total_cases:,}")
    print(f"  Events: {quality_report.total_events:,}")
    print(f"  Valid: {quality_report.is_valid}")
    
    if not quality_report.is_valid:
        print("  CRITICAL ISSUES:")
        for issue in quality_report.critical_issues:
            print(f"    - {issue}")
        sys.exit(1)
    
    # 4. Split data
    print("\n[4/7] Splitting data...")
    train_df, test_df = TemporalSplitter.split(df, schema, args.train_ratio)
    split_info = TemporalSplitter.get_split_info(train_df, test_df, schema)
    print(f"  Train: {split_info['train_cases']:,} cases, {split_info['train_events']:,} events")
    print(f"  Test: {split_info['test_cases']:,} cases, {split_info['test_events']:,} events")
    
    # Validate no leakage
    leakage_validator = LeakageValidator()
    leakage_report = leakage_validator.validate_all(train_df, test_df, schema)
    
    if not leakage_report.is_valid:
        print("\n  DATA LEAKAGE DETECTED!")
        for check in leakage_report.failed_checks:
            print(f"    [{check.severity}] {check.message}")
        sys.exit(1)
    print("  [OK] No data leakage detected")
    
    # 5. Engineer features (includes LLM domain analysis)
    print("\n[5/7] Engineering features (including LLM domain-specific features)...")
    feature_engineer = FeatureEngineer(schema)
    
    if args.force_regenerate:
        feature_engineer.llm_engineer.fit(train_df, force_regenerate=True)
    
    train_features = feature_engineer.fit_transform(train_df)
    
    # FIX: Use include_targets=True for evaluation
    test_features = feature_engineer.transform(test_df, include_targets=True)
    
    print(f"  Train samples: {len(train_features):,}")
    print(f"  Test samples: {len(test_features):,}")
    print(f"  Total features: {len(feature_engineer.get_feature_names())}")
    
    # Show domain analysis
    domain_analysis = feature_engineer.get_domain_analysis()
    if domain_analysis:
        print(f"\n  Domain Analysis:")
        print(f"    Domain: {domain_analysis.domain}")
        print(f"    Description: {domain_analysis.process_description[:80]}...")
        print(f"    LLM Features: {len(feature_engineer.llm_engineer.generated_features)}")
    
    # 6. Train models
    print("\n[6/7] Training models...")
    trainer = ModelTrainer()
    results = trainer.train(train_features)
    
    for name, result in results.items():
        print(f"  {name}: CV Mean = {result.cv_mean:.4f} (+/- {result.cv_std:.4f})")
    
    # 7. Evaluate
    print("\n[7/7] Evaluating on test set...")
    eval_results = trainer.evaluate(test_features)
    
    for name, metrics in eval_results.items():
        print(f"\n  {name}:")
        for metric, value in metrics.items():
            print(f"    {metric}: {value:.4f}")
    
    # Save models
    print("\n" + "=" * 60)
    print("SAVING MODELS")
    print("=" * 60)
    
    joblib.dump(trainer.models, output_dir / 'models.joblib')
    joblib.dump(trainer.feature_cols, output_dir / 'feature_cols.joblib')
    joblib.dump(feature_engineer, output_dir / 'feature_engineer.joblib')
    joblib.dump(schema, output_dir / 'schema.joblib')
    
    # Save metadata
    metadata = {
        'train_cases': split_info['train_cases'],
        'test_cases': split_info['test_cases'],
        'feature_count': len(feature_engineer.get_feature_names()),
        'domain': domain_analysis.domain if domain_analysis else 'unknown',
        'llm_features_count': len(feature_engineer.llm_engineer.generated_features),
        'results': {k: {'cv_mean': v.cv_mean, 'cv_std': v.cv_std} for k, v in results.items()},
        'eval_results': eval_results,
    }
    
    with open(output_dir / 'metadata.json', 'w') as f:
        json.dump(metadata, f, indent=2, default=str)
    
    print(f"\nModels saved to {output_dir}")
    print("\nTraining complete!")

if __name__ == '__main__':
    main()
