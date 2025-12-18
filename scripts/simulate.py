#!/usr/bin/env python
"""
Real-time simulation script for Process Failure Predictor.

Trains on 90% of data, then simulates real-time predictions on 10% test data,
processing events one-by-one as they would arrive in production.

Usage:
    python scripts/simulate.py --input data/BPI_2017.xes --output simulation_results/
"""
import argparse
import json
from pathlib import Path
import sys
import logging
from datetime import datetime
import csv

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
import numpy as np
import joblib

from src.ingestion.xes_parser import XESParser
from src.ingestion.schema_detector import SchemaDetector
from src.ingestion.validator import DataValidator
from src.ingestion.splitter import TemporalSplitter
from src.validation.leakage import LeakageValidator
from src.features.engineer import FeatureEngineer
from src.training.trainer import ModelTrainer
from src.prediction.hybrid import HybridPredictor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def simulate_realtime(
    test_df: pd.DataFrame,
    schema,
    feature_engineer: FeatureEngineer,
    predictor: HybridPredictor,
    output_dir: Path
):
    """
    Simulate real-time prediction on test data.
    
    Process events in chronological order, building up prefixes and making
    predictions after each event arrives - exactly as would happen in production.
    """
    case_col = schema.case_id
    ts_col = schema.timestamp
    act_col = schema.activity
    
    # Sort all events by timestamp (global ordering)
    test_df = test_df.sort_values(ts_col).reset_index(drop=True)
    
    # Track state per case: events seen so far
    case_prefixes = {}  # case_id -> list of event dicts
    
    # Compute ground truth for each case
    case_ground_truth = {}
    for case_id, case_df in test_df.groupby(case_col):
        case_df = case_df.sort_values(ts_col)
        case_ground_truth[case_id] = {
            'total_events': len(case_df),
            'total_duration': (case_df[ts_col].iloc[-1] - case_df[ts_col].iloc[0]).total_seconds(),
            'final_activity': case_df[act_col].iloc[-1],
            'activities': case_df[act_col].tolist(),
        }
    
    # Results storage
    predictions = []
    
    # Metrics tracking
    time_errors = []
    outcome_correct = 0
    outcome_total = 0
    
    print("\n" + "=" * 60)
    print("REAL-TIME SIMULATION")
    print("=" * 60)
    print(f"Total events to process: {len(test_df):,}")
    print(f"Total cases: {len(case_ground_truth):,}")
    print()
    
    # Process events chronologically
    for idx, event in test_df.iterrows():
        case_id = event[case_col]
        timestamp = event[ts_col]
        activity = event[act_col]
        
        # Initialize case if first event
        if case_id not in case_prefixes:
            case_prefixes[case_id] = []
        
        # Add event to case prefix
        case_prefixes[case_id].append({
            case_col: case_id,
            ts_col: timestamp,
            act_col: activity,
            **{k: event[k] for k in event.index if k not in [case_col, ts_col, act_col]}
        })
        
        # Build prefix DataFrame for feature extraction
        prefix_df = pd.DataFrame(case_prefixes[case_id])
        prefix_df[ts_col] = pd.to_datetime(prefix_df[ts_col])
        
        prefix_len = len(case_prefixes[case_id])
        ground_truth = case_ground_truth[case_id]
        
        # Calculate actual remaining values
        elapsed = (timestamp - prefix_df[ts_col].iloc[0]).total_seconds()
        actual_remaining_time = max(0, ground_truth['total_duration'] - elapsed)
        actual_remaining_events = ground_truth['total_events'] - prefix_len
        is_last_event = prefix_len == ground_truth['total_events']
        
        # Get next activity (if not last event)
        actual_next_activity = None
        if prefix_len < ground_truth['total_events']:
            actual_next_activity = ground_truth['activities'][prefix_len]
        
        # Generate features for this prefix (without targets - simulating production)
        try:
            features = feature_engineer.transform(prefix_df, include_targets=False)
            prediction = predictor.predict(features)[0] if len(features) > 0 else None
        except Exception as e:
            logger.warning(f"Prediction failed for case {case_id}, event {prefix_len}: {e}")
            prediction = None
        
        # Record result
        result = {
            'case_id': case_id,
            'event_number': prefix_len,
            'timestamp': str(timestamp),
            'activity': activity,
            'prediction_method': prediction['method'] if prediction else 'error',
            
            # Predictions
            'pred_remaining_time': prediction['remaining_time']['estimate_seconds'] if prediction else None,
            'pred_remaining_time_lower': prediction['remaining_time']['ci_lower'] if prediction else None,
            'pred_remaining_time_upper': prediction['remaining_time']['ci_upper'] if prediction else None,
            'pred_outcome_complete': prediction['outcome']['complete'] if prediction else None,
            'pred_next_activity': prediction['next_activity']['predicted'] if prediction else None,
            'pred_risk_level': prediction['risk_score']['level'] if prediction else None,
            'confidence': prediction['uncertainty']['confidence'] if prediction else None,
            
            # Actuals
            'actual_remaining_time': actual_remaining_time,
            'actual_remaining_events': actual_remaining_events,
            'actual_is_complete': int(is_last_event),
            'actual_next_activity': actual_next_activity,
        }
        predictions.append(result)
        
        # Update running metrics
        if prediction and prediction['remaining_time']['estimate_seconds'] is not None:
            time_errors.append(abs(prediction['remaining_time']['estimate_seconds'] - actual_remaining_time))
        
        if prediction and is_last_event:
            # For completed cases, check if we predicted completion correctly
            pred_complete = prediction['outcome']['complete'] > 0.5
            if pred_complete:
                outcome_correct += 1
            outcome_total += 1
        
        # Progress update every 1000 events
        if (idx + 1) % 1000 == 0:
            current_mae = np.mean(time_errors) if time_errors else 0
            current_acc = outcome_correct / outcome_total if outcome_total > 0 else 0
            print(f"  Processed {idx + 1:,} events | Running MAE: {current_mae:.1f}s | Outcome Acc: {current_acc:.2%}")
    
    # Save results
    print("\n" + "=" * 60)
    print("SIMULATION COMPLETE")
    print("=" * 60)
    
    # Write predictions CSV
    predictions_path = output_dir / 'predictions.csv'
    with open(predictions_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=predictions[0].keys())
        writer.writeheader()
        writer.writerows(predictions)
    print(f"Predictions saved to: {predictions_path}")
    
    # Compute final metrics
    final_mae = np.mean(time_errors) if time_errors else 0
    final_rmse = np.sqrt(np.mean([e**2 for e in time_errors])) if time_errors else 0
    final_outcome_acc = outcome_correct / outcome_total if outcome_total > 0 else 0
    
    summary = {
        'total_events_processed': len(predictions),
        'total_cases': len(case_ground_truth),
        'metrics': {
            'remaining_time_mae_seconds': final_mae,
            'remaining_time_rmse_seconds': final_rmse,
            'outcome_accuracy': final_outcome_acc,
        },
        'predictions_file': str(predictions_path),
        'timestamp': datetime.now().isoformat(),
    }
    
    summary_path = output_dir / 'summary.json'
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2)
    print(f"Summary saved to: {summary_path}")
    
    print(f"\nFinal Metrics:")
    print(f"  Remaining Time MAE: {final_mae:.2f} seconds ({final_mae/3600:.2f} hours)")
    print(f"  Remaining Time RMSE: {final_rmse:.2f} seconds")
    print(f"  Outcome Accuracy: {final_outcome_acc:.2%}")
    
    return predictions, summary


def main():
    parser = argparse.ArgumentParser(description='Simulate real-time predictions on test data')
    parser.add_argument('--input', type=str, required=True, help='Path to XES file')
    parser.add_argument('--output', type=str, default='simulation_results/', help='Output directory')
    parser.add_argument('--train-ratio', type=float, default=0.9, help='Train ratio (default: 0.9)')
    parser.add_argument('--save-models', action='store_true', help='Save trained models')
    
    args = parser.parse_args()
    
    output_dir = Path(args.output)
    output_dir.mkdir(exist_ok=True, parents=True)
    
    print("=" * 60)
    print("PROCESS FAILURE PREDICTOR - SIMULATION MODE")
    print("=" * 60)
    
    # 1. Parse XES
    print("\n[1/6] Parsing XES file...")
    xes_parser = XESParser()
    df = xes_parser.parse(args.input)
    print(f"  Loaded {len(df):,} events")
    
    # 2. Detect schema
    print("\n[2/6] Detecting schema...")
    schema_detector = SchemaDetector()
    schema = schema_detector.detect(df)
    print(f"  Case ID: {schema.case_id}")
    print(f"  Activity: {schema.activity}")
    print(f"  Timestamp: {schema.timestamp}")
    
    # 3. Validate data
    print("\n[3/6] Validating data quality...")
    validator = DataValidator()
    quality_report = validator.validate(df, schema)
    print(f"  Cases: {quality_report.total_cases:,}")
    print(f"  Events: {quality_report.total_events:,}")
    
    if not quality_report.is_valid:
        print("  CRITICAL ISSUES:")
        for issue in quality_report.critical_issues:
            print(f"    - {issue}")
        sys.exit(1)
    
    # 4. Split data 90/10
    print(f"\n[4/6] Splitting data ({args.train_ratio:.0%} train / {1-args.train_ratio:.0%} test)...")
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
    
    # 5. Train models on training data
    # 5. Train models on training data
    print("\n[5/6] Training models on training data...")
    
    # Feature caching logic
    cache_dir = output_dir / 'cache'
    cache_dir.mkdir(exist_ok=True)
    features_cache_path = cache_dir / 'train_features.parquet'
    fe_cache_path = cache_dir / 'feature_engineer.joblib'
    
    feature_engineer = None
    train_features = None
    
    # 1. Try to load features
    if features_cache_path.exists():
        try:
            print(f"  Loading cached training features from {features_cache_path}...")
            train_features = pd.read_parquet(features_cache_path)
            print("  [OK] Loaded cached features.")
        except Exception as e:
            print(f"  [WARN] Failed to load feature cache: {e}. Will regenerate.")
            train_features = None
            
    # 2. Try to load or re-fit FeatureEngineer
    if train_features is not None:
        if fe_cache_path.exists():
            try:
                print(f"  Loading cached FeatureEngineer from {fe_cache_path}...")
                feature_engineer = joblib.load(fe_cache_path)
                print("  [OK] Loaded cached engineer.")
            except Exception as e:
                print(f"  [WARN] Failed to load engineer cache: {e}. Re-fitting...")
                feature_engineer = None
        
        if feature_engineer is None:
            # Re-fit engineer (fast, as it uses LLM cache)
            print("  Re-fitting FeatureEngineer (using cached/fast mode)...")
            feature_engineer = FeatureEngineer(schema)
            
            # Manual fit steps from engineer.py (skip the slow feature generation):
            df_sorted = train_df.sort_values([schema.case_id, schema.timestamp])
            feature_engineer.activity_encoder.fit(df_sorted[schema.activity].fillna('__UNKNOWN__').astype(str))
            if schema.resource and schema.resource in df_sorted.columns:
                feature_engineer.resource_encoder.fit(df_sorted[schema.resource].fillna('__UNKNOWN__').astype(str))
            feature_engineer._compute_reference_stats(df_sorted)
            feature_engineer._compute_activity_transitions(df_sorted)
            feature_engineer.llm_engineer.fit(df_sorted)
            feature_engineer._fitted = True
            
            # Note: Scaler fitting is skipped - features won't be scaled during prediction
            # This is acceptable for now as the models were trained on unscaled features anyway
            
            # Try to save (may fail due to unpickleable objects, that's OK)
            try:
                if hasattr(feature_engineer, 'llm_engineer'):
                    feature_engineer.llm_engineer.llm_client = None
                    if hasattr(feature_engineer.llm_engineer, 'domain_analyzer'):
                        feature_engineer.llm_engineer.domain_analyzer.llm_client = None
                    if hasattr(feature_engineer.llm_engineer, 'feature_generator'):
                        feature_engineer.llm_engineer.feature_generator.llm_client = None
                
                joblib.dump(feature_engineer, fe_cache_path)
                print("  [OK] Re-fitted and saved FeatureEngineer.")
            except Exception as e:
                print(f"  [WARN] Failed to save FeatureEngineer: {e}")

    # 3. Generate from scratch if needed
    if train_features is None:
        feature_engineer = FeatureEngineer(schema)
        print("  Generating features (this may take a while)...")
        train_features = feature_engineer.fit_transform(train_df)
        
        # Save to cache
        print(f"  Saving features to cache {features_cache_path}...")
        try:
            train_features.to_parquet(features_cache_path)
            
            # Cleanup unpickleable objects
            if hasattr(feature_engineer, 'llm_engineer'):
                feature_engineer.llm_engineer.llm_client = None
                if hasattr(feature_engineer.llm_engineer, 'domain_analyzer'):
                    feature_engineer.llm_engineer.domain_analyzer.llm_client = None
                if hasattr(feature_engineer.llm_engineer, 'feature_generator'):
                    feature_engineer.llm_engineer.feature_generator.llm_client = None
            
            joblib.dump(feature_engineer, fe_cache_path)
        except Exception as e:
            print(f"  [WARN] Failed to save cache: {e}")
        
    print(f"  Train samples: {len(train_features):,}")
    print(f"  Total features: {len(feature_engineer.get_feature_names())}")
    
    trainer = ModelTrainer()

    results = trainer.train(train_features)
    
    for name, result in results.items():
        print(f"  {name}: CV Mean = {result.cv_mean:.4f} (+/- {result.cv_std:.4f})")
    
    # Create predictor
    predictor = HybridPredictor(
        models=trainer.models,
        feature_cols=trainer.feature_cols,
        reference_stats=feature_engineer.reference_stats,
        activity_encoder=feature_engineer.activity_encoder
    )
    
    # Save models if requested
    if args.save_models:
        models_dir = output_dir / 'models'
        models_dir.mkdir(exist_ok=True)
        joblib.dump(trainer.models, models_dir / 'models.joblib')
        joblib.dump(trainer.feature_cols, models_dir / 'feature_cols.joblib')
        joblib.dump(feature_engineer, models_dir / 'feature_engineer.joblib')
        joblib.dump(schema, models_dir / 'schema.joblib')
        print(f"  Models saved to {models_dir}")
    
    # 6. Simulate real-time predictions on test data
    print("\n[6/6] Running real-time simulation on test data...")
    predictions, summary = simulate_realtime(
        test_df=test_df,
        schema=schema,
        feature_engineer=feature_engineer,
        predictor=predictor,
        output_dir=output_dir
    )
    
    print("\n" + "=" * 60)
    print("SIMULATION COMPLETE!")
    print("=" * 60)


if __name__ == '__main__':
    main()
