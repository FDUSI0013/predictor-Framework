from pydantic_settings import BaseSettings
from typing import Dict, Optional
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class Settings(BaseSettings):
    # Data settings
    TRAIN_RATIO: float = 0.90
    MIN_EVENTS_FOR_ML: int = 3
    FULL_ML_EVENTS: int = 6
    
    # Model settings
    N_ESTIMATORS: int = 100
    MAX_DEPTH: int = 6
    LEARNING_RATE: float = 0.1
    CV_SPLITS: int = 5
    UNCERTAINTY_ENSEMBLE_SIZE: int = 3
    EARLY_STOPPING_ROUNDS: int = 10
    
    # Confidence thresholds by prefix length
    CONFIDENCE_THRESHOLDS: Dict[int, float] = {
        1: 0.80, 2: 0.70, 3: 0.60, 4: 0.50, 5: 0.40
    }
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.30
    
    # Feature AUC threshold for leakage detection
    LEAKAGE_AUC_THRESHOLD: float = 0.95
    
    # LLM Settings (Required)
    ANTHROPIC_API_KEY: Optional[str] = None
    LLM_MODEL: str = "claude-sonnet-4-20250514"
    LLM_MAX_TOKENS: int = 4096
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_FEATURES_TO_GENERATE: int = 15
    LLM_CACHE_ENABLED: bool = True
    LLM_CACHE_DIR: str = ".feature_cache"
    
    # API settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    class Config:
        env_file = ".env"

settings = Settings()
logger = logging.getLogger(__name__)
