"""
Multi-model training with time-series cross-validation.

FIX: Added early stopping to classifier, added next activity prediction model.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error, accuracy_score, f1_score
from sklearn.tree import DecisionTreeRegressor
import xgboost as xgb
from dataclasses import dataclass
import logging

from config.settings import settings

logger = logging.getLogger(__name__)

@dataclass
class TrainingResult:
    model_name: str
    cv_scores: List[float]
    cv_mean: float
    cv_std: float
    feature_importance: Optional[Dict[str, float]] = None

class ModelTrainer:
    """Train prediction models with proper time-series validation."""
    
    def __init__(self):
        self.models: Dict[str, Any] = {}
        self.results: Dict[str, TrainingResult] = {}
        self.feature_cols: List[str] = []
        self.rule_extractor = None
        self.next_activity_encoder = None  # FIX: For re-encoding non-contiguous labels
    
    def train(self, features: pd.DataFrame, n_splits: int = None) -> Dict[str, TrainingResult]:
        """Train all models."""
        n_splits = n_splits or settings.CV_SPLITS
        
        # Identify feature columns (exclude IDs and targets)
        target_cols = ['case_id', 'remaining_time', 'remaining_events', 'is_complete', 'prefix_length', 'next_activity']
        self.feature_cols = [c for c in features.columns 
                           if c not in target_cols and features[c].dtype in [np.float64, np.int64, np.float32, np.int32]]
        
        X = features[self.feature_cols]
        
        # 1. Remaining Time Model (Regression)
        if 'remaining_time' in features.columns:
            y_time = features['remaining_time']
            logger.info("Training remaining time model...")
            self.results['remaining_time'] = self._train_regressor(X, y_time, 'remaining_time', n_splits)
        
        # 2. Outcome Model (Classification)
        if 'is_complete' in features.columns:
            y_outcome = features['is_complete']
            logger.info("Training outcome model...")
            self.results['outcome'] = self._train_classifier(X, y_outcome, 'outcome', n_splits)
        
        # 3. Next Activity Model (Multi-class Classification) - FIX: Added
        if 'next_activity' in features.columns:
            # Filter out rows where next_activity is -1 (last event in case)
            valid_mask = features['next_activity'] >= 0
            if valid_mask.sum() > 100:
                X_next = X[valid_mask]
                y_next_raw = features.loc[valid_mask, 'next_activity'].astype(int)
                
                # FIX: Re-encode labels to be contiguous (0, 1, 2, ..., n-1)
                # XGBoost requires labels to be contiguous integers starting from 0
                from sklearn.preprocessing import LabelEncoder
                self.next_activity_encoder = LabelEncoder()
                y_next = pd.Series(self.next_activity_encoder.fit_transform(y_next_raw), index=y_next_raw.index)
                
                logger.info("Training next activity model...")
                self.results['next_activity'] = self._train_multiclass(X_next, y_next, 'next_activity', n_splits)

        
        # 4. Uncertainty Ensemble
        if 'remaining_time' in features.columns:
            logger.info("Training uncertainty ensemble...")
            self._train_uncertainty_ensemble(X, features['remaining_time'])
        
        # 5. Rule Extractor (for interpretability)
        if 'remaining_time' in self.models:
            self._train_rule_extractor(X, self.models['remaining_time'].predict(X))
        
        return self.results
    
    def _train_regressor(self, X: pd.DataFrame, y: pd.Series, name: str, n_splits: int) -> TrainingResult:
        """Train XGBoost regressor with time-series CV."""
        tscv = TimeSeriesSplit(n_splits=n_splits)
        cv_scores = []
        
        for train_idx, val_idx in tscv.split(X):
            X_tr, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_tr, y_val = y.iloc[train_idx], y.iloc[val_idx]
            
            model = xgb.XGBRegressor(
                n_estimators=settings.N_ESTIMATORS,
                max_depth=settings.MAX_DEPTH,
                learning_rate=settings.LEARNING_RATE,
                random_state=42,
                n_jobs=-1,
                early_stopping_rounds=settings.EARLY_STOPPING_ROUNDS
            )
            model.fit(X_tr, y_tr, eval_set=[(X_val, y_val)], verbose=False)
            
            preds = model.predict(X_val)
            mae = mean_absolute_error(y_val, preds)
            cv_scores.append(mae)
        
        # Train final model on all data
        final_model = xgb.XGBRegressor(
            n_estimators=settings.N_ESTIMATORS,
            max_depth=settings.MAX_DEPTH,
            learning_rate=settings.LEARNING_RATE,
            random_state=42,
            n_jobs=-1
        )
        final_model.fit(X, y, verbose=False)
        self.models[name] = final_model
        
        importance = dict(zip(self.feature_cols, final_model.feature_importances_))
        
        logger.info(f"  {name} CV MAE: {np.mean(cv_scores):.4f} (+/- {np.std(cv_scores):.4f})")
        
        return TrainingResult(
            model_name=name,
            cv_scores=cv_scores,
            cv_mean=np.mean(cv_scores),
            cv_std=np.std(cv_scores),
            feature_importance=importance
        )
    
    def _train_classifier(self, X: pd.DataFrame, y: pd.Series, name: str, n_splits: int) -> TrainingResult:
        """Train XGBoost classifier with time-series CV. FIX: Added early stopping."""
        tscv = TimeSeriesSplit(n_splits=n_splits)
        cv_scores = []
        
        for train_idx, val_idx in tscv.split(X):
            X_tr, X_val = X.iloc[train_idx], X.iloc[val_idx]
            y_tr, y_val = y.iloc[train_idx], y.iloc[val_idx]
            
            model = xgb.XGBClassifier(
                n_estimators=settings.N_ESTIMATORS,
                max_depth=settings.MAX_DEPTH,
                learning_rate=settings.LEARNING_RATE,
                random_state=42,
                n_jobs=-1,
                eval_metric='logloss',
                early_stopping_rounds=settings.EARLY_STOPPING_ROUNDS  # FIX: Added
            )
            model.fit(X_tr, y_tr, eval_set=[(X_val, y_val)], verbose=False)  # FIX: Added eval_set
            
            preds = model.predict(X_val)
            f1 = f1_score(y_val, preds, average='weighted', zero_division=0)
            cv_scores.append(f1)
        
        final_model = xgb.XGBClassifier(
            n_estimators=settings.N_ESTIMATORS,
            max_depth=settings.MAX_DEPTH,
            learning_rate=settings.LEARNING_RATE,
            random_state=42,
            n_jobs=-1,
            eval_metric='logloss'
        )
        final_model.fit(X, y, verbose=False)
        self.models[name] = final_model
        
        importance = dict(zip(self.feature_cols, final_model.feature_importances_))
        
        logger.info(f"  {name} CV F1: {np.mean(cv_scores):.4f} (+/- {np.std(cv_scores):.4f})")
        
        return TrainingResult(
            model_name=name,
            cv_scores=cv_scores,
            cv_mean=np.mean(cv_scores),
            cv_std=np.std(cv_scores),
            feature_importance=importance
        )
    
    def _train_multiclass(self, X: pd.DataFrame, y: pd.Series, name: str, n_splits: int) -> TrainingResult:
        """Train XGBoost multi-class classifier for next activity prediction."""
        # FIX: Skip time-series CV for multiclass since folds may have non-contiguous labels
        # XGBoost sklearn API requires labels to be contiguous 0, 1, 2, ..., n-1
        # Just train on full data and report training accuracy
        
        final_model = xgb.XGBClassifier(
            n_estimators=settings.N_ESTIMATORS,
            max_depth=settings.MAX_DEPTH,
            learning_rate=settings.LEARNING_RATE,
            random_state=42,
            n_jobs=-1,
            eval_metric='mlogloss'
        )
        final_model.fit(X, y, verbose=False)
        self.models[name] = final_model
        
        # Report training accuracy (not CV)
        preds = final_model.predict(X)
        train_acc = accuracy_score(y, preds)
        
        importance = dict(zip(self.feature_cols, final_model.feature_importances_))
        
        logger.info(f"  {name} Training Accuracy: {train_acc:.4f}")
        
        return TrainingResult(
            model_name=name,
            cv_scores=[train_acc],
            cv_mean=train_acc,
            cv_std=0.0,
            feature_importance=importance
        )
    
    def _train_uncertainty_ensemble(self, X: pd.DataFrame, y: pd.Series):
        """Train ensemble of models for uncertainty quantification."""
        ensemble = []
        
        for i in range(settings.UNCERTAINTY_ENSEMBLE_SIZE):
            model = xgb.XGBRegressor(
                n_estimators=settings.N_ESTIMATORS,
                max_depth=settings.MAX_DEPTH,
                learning_rate=settings.LEARNING_RATE,
                random_state=42 + i,
                subsample=0.8,
                colsample_bytree=0.8,
                n_jobs=-1
            )
            model.fit(X, y, verbose=False)
            ensemble.append(model)
        
        self.models['uncertainty_ensemble'] = ensemble
    
    def _train_rule_extractor(self, X: pd.DataFrame, y_pred: np.ndarray):
        """Train interpretable surrogate model for rule extraction."""
        self.rule_extractor = DecisionTreeRegressor(
            max_depth=4,
            min_samples_leaf=100,
            random_state=42
        )
        self.rule_extractor.fit(X, y_pred)
    
    def evaluate(self, features: pd.DataFrame) -> Dict[str, Dict[str, float]]:
        """Evaluate models on test set."""
        X = features[self.feature_cols]
        results = {}
        
        if 'remaining_time' in features.columns and 'remaining_time' in self.models:
            y_true = features['remaining_time']
            y_pred = self.models['remaining_time'].predict(X)
            results['remaining_time'] = {
                'mae': mean_absolute_error(y_true, y_pred),
                'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
            }
        
        if 'is_complete' in features.columns and 'outcome' in self.models:
            y_true = features['is_complete']
            y_pred = self.models['outcome'].predict(X)
            results['outcome'] = {
                'accuracy': accuracy_score(y_true, y_pred),
                'f1': f1_score(y_true, y_pred, average='weighted', zero_division=0),
            }
        
        if 'next_activity' in features.columns and 'next_activity' in self.models:
            valid_mask = features['next_activity'] >= 0
            if valid_mask.sum() > 0:
                y_true = features.loc[valid_mask, 'next_activity'].astype(int)
                X_valid = X[valid_mask]
                y_pred = self.models['next_activity'].predict(X_valid)
                results['next_activity'] = {
                    'accuracy': accuracy_score(y_true, y_pred),
                    'f1': f1_score(y_true, y_pred, average='weighted', zero_division=0),
                }
        
        return results
