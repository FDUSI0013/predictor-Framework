#!/usr/bin/env python
"""
Start the prediction API server.

Usage:
    python scripts/serve.py --models models/

FIX: Passes activity_encoder to HybridPredictor for next activity decoding.
"""
import argparse
from pathlib import Path
import sys
import logging

sys.path.insert(0, str(Path(__file__).parent.parent))

import joblib
import uvicorn

from src.api.main import app, app_state
from src.prediction.hybrid import HybridPredictor
from src.prediction.explainer import PredictionExplainer
from config.settings import settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description='Serve Prediction API')
    parser.add_argument('--models', type=str, default='models/', help='Models directory')
    parser.add_argument('--host', type=str, default=settings.API_HOST)
    parser.add_argument('--port', type=int, default=settings.API_PORT)
    
    args = parser.parse_args()
    models_dir = Path(args.models)
    
    print("Loading models...")
    models = joblib.load(models_dir / 'models.joblib')
    feature_cols = joblib.load(models_dir / 'feature_cols.joblib')
    feature_engineer = joblib.load(models_dir / 'feature_engineer.joblib')
    schema = joblib.load(models_dir / 'schema.joblib')
    
    print(f"  Domain: {feature_engineer.get_domain_analysis().domain}")
    print(f"  Features: {len(feature_cols)}")
    print(f"  LLM Features: {len(feature_engineer.llm_engineer.generated_features)}")
    
    # FIX: Pass activity_encoder for next activity decoding
    predictor = HybridPredictor(
        models=models,
        feature_cols=feature_cols,
        reference_stats=feature_engineer.reference_stats,
        activity_encoder=feature_engineer.activity_encoder
    )
    
    explainer = PredictionExplainer(
        model=models.get('remaining_time'),
        feature_names=feature_cols
    )
    
    app_state['model_loaded'] = True
    app_state['model_version'] = '1.0.0'
    app_state['predictor'] = predictor
    app_state['feature_engineer'] = feature_engineer
    app_state['explainer'] = explainer
    app_state['domain_analysis'] = feature_engineer.get_domain_analysis()
    
    print(f"\nStarting server at http://{args.host}:{args.port}")
    print(f"API docs at http://{args.host}:{args.port}/docs")
    
    uvicorn.run(app, host=args.host, port=args.port)

if __name__ == '__main__':
    main()
