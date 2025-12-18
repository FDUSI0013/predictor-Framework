# Process Failure Predictor

A production-ready, domain-agnostic system for predicting process failures from XES event logs. Features LLM-powered domain-specific feature generation, explainable predictions via SHAP, and uncertainty quantification.

## Key Features

- **XES Ingestion**: Parses IEEE 1849 format event logs from any business process
- **25+ Domain-Agnostic Features**: Temporal, sequence, and cyclical features without domain expertise
- **LLM-Powered Domain Analysis**: Uses Claude to understand your process and generate tailored features
- **Strict Data Leakage Prevention**: Temporal splits only, prefix-only features, automated validation
- **Cold Start Handling**: Hybrid rules/ML approach for short traces
- **Explainable Predictions**: SHAP values + natural language explanations
- **Uncertainty Quantification**: Confidence intervals and threshold-based decisions
- **Production Ready**: <100ms latency, proper error handling, REST API

## Quick Start

### 1. Install Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Create .env file with your Anthropic API key
echo "ANTHROPIC_API_KEY=your_api_key_here" > .env
```

### 3. Run Tests

```bash
# Run all tests (especially the critical leakage tests)
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src
```

### 4. Train a Model

```bash
# Train on a BPI Challenge dataset
python scripts/train.py --input data/BPI_Challenge_2017.xes --output models/

# Force regenerate LLM features (if you want fresh domain analysis)
python scripts/train.py --input data/your_data.xes --output models/ --force-regenerate
```

### 5. Start the API Server

```bash
python scripts/serve.py --models models/
```

### 6. Make Predictions

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "case_id": "test_001",
    "events": [
      {"activity": "Submit Application", "timestamp": "2024-01-15T09:00:00"},
      {"activity": "Review", "timestamp": "2024-01-15T11:00:00"}
    ]
  }'
```

## Project Structure

```
process_failure_predictor/
├── config/
│   └── settings.py          # Configuration with Pydantic
├── src/
│   ├── ingestion/           # XES parsing, schema detection, validation
│   ├── features/            # Feature engineering (domain-agnostic + LLM)
│   ├── llm/                 # LLM integration (domain analysis, feature generation)
│   ├── training/            # Model training with time-series CV
│   ├── prediction/          # Hybrid predictor, SHAP explainer
│   ├── validation/          # Leakage detection
│   └── api/                 # FastAPI application
├── scripts/
│   ├── train.py             # Training script
│   └── serve.py             # API server script
└── tests/
    └── test_leakage.py      # Critical leakage prevention tests
```

## Key Design Decisions

### 1. No Data Leakage

The #1 cause of invalid ML models in process mining is data leakage. This system prevents it through:

- **Temporal splits only**: Cases are split by when they START, never randomly
- **Prefix-only features**: Features only use events seen so far, never future events
- **Automated validation**: `LeakageValidator` runs before every training

### 2. Domain-Specific Models

Each model is trained for a specific process type. A model trained on loan applications should NOT be used for insurance claims. The LLM analyzes your domain and generates features specific to it.

### 3. Cold Start Handling

The `HybridPredictor` uses different strategies based on trace length:
- **1-2 events**: Rules only (insufficient data for ML)
- **3-5 events**: Blend of rules + ML
- **6+ events**: Full ML predictions

### 4. Explainability

Every prediction includes:
- SHAP values for feature contributions
- Natural language explanation summary
- Risk level with confidence interval
- Actionable recommendations

## API Endpoints

### Health Check

```
GET /health
```

Returns server status, model info, and uptime.

### Prediction

```
POST /predict
```

Request body:
```json
{
  "case_id": "string",
  "events": [
    {
      "activity": "string",
      "timestamp": "2024-01-15T09:00:00",
      "resource": "optional_string",
      "attributes": {"optional": "dict"}
    }
  ]
}
```

Response includes:
- Remaining time estimate with confidence interval
- Next activity prediction
- Outcome probability (complete/incomplete)
- Risk score with level (LOW/MEDIUM/HIGH/CRITICAL)
- Uncertainty metrics
- Explanation with top factors
- Recommendations

## Configuration

Key settings in `config/settings.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `TRAIN_RATIO` | 0.9 | Train/test split ratio |
| `MIN_EVENTS_FOR_ML` | 3 | Minimum events before using ML |
| `FULL_ML_EVENTS` | 6 | Events needed for full ML (no rules blend) |
| `LEAKAGE_AUC_THRESHOLD` | 0.95 | AUC threshold for detecting leaky features |
| `LLM_MAX_FEATURES_TO_GENERATE` | 15 | Number of domain-specific features to generate |

## Testing

The test suite includes critical tests for:

- **Temporal split validation**: Ensures no time overlap between train/test
- **Case overlap detection**: Verifies no cases in both sets
- **Feature AUC monitoring**: Detects suspiciously predictive features
- **Cold start behavior**: Validates hybrid predictor strategy
- **Feature engineering**: Tests include_targets parameter

Run the full suite before any deployment:

```bash
pytest tests/ -v
```

## Sample Datasets

Download BPI Challenge datasets for testing:

- [BPI Challenge 2017](https://data.4tu.nl/articles/dataset/BPI_Challenge_2017/12696884) - Loan applications
- [BPI Challenge 2019](https://data.4tu.nl/articles/dataset/BPI_Challenge_2019/12715853) - Purchase orders

## Troubleshooting

### "ANTHROPIC_API_KEY is required"

Set your API key in `.env` file or as environment variable:
```bash
export ANTHROPIC_API_KEY=your_key_here
```

### "RestrictedPython is REQUIRED"

Install the security sandbox:
```bash
pip install RestrictedPython>=7.0
```

### "Temporal leakage detected"

Your data split has overlapping cases. This is a critical error - check your data for cases that span across both train and test periods.

### Low prediction confidence

This is expected for short traces (cold start). The system uses rules-based predictions until enough events are observed.

## License

MIT License
