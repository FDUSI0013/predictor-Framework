# Insurance Claims Portal — FD PrediX

An enterprise-grade insurance claims intelligence platform powered by machine learning and LLM-driven insights. Built for both insurance process analysts and policyholders, FD PrediX provides real-time claim monitoring, AI-driven risk scoring, and a seamless claim submission experience.

## Key Features

### 🛡️ Claims Operations Dashboard
- Real-time monitoring of incoming insurance claims with AI-driven risk prediction
- KPI tiles: total claims, high-risk alerts, average risk score, total claim amount
- Live activity feed with toast notifications for newly ingested claims
- Filterable claim queue with search, status, and risk-level filters

### 📋 Claim Detail View
- Deep-dive into individual claims with full event timeline
- Risk gauge visualization with calibrated risk scores
- AI-generated recommendations and risk factor analysis
- Process timeline showing each activity with status indicators

### 📝 Customer Portal
- Professional claim submission interface for policyholders
- Streamlined documentation and incident reporting
- Real-time submission confirmation and status tracking

### ⚙️ Settings & Quick Setup
- One-click Quick Setup wizard (Upload → Split → Train → Evaluate)
- Model management with training status monitoring
- Auto-ingestion engine controls (start/stop/status)
- Pipeline configuration for data processing

### 🤖 AI-Powered Intelligence (Fulcrum AI)
- Natural language explanations of risk predictions
- Contextual, actionable recommendations for claims processing
- Risk narratives for identified issues
- Optional LLM integration — system works fully without it using rule-based fallbacks

### 🔄 Live Simulation & Auto-Ingestion
- Auto-ingestion engine simulates real-time streaming claim events
- Configurable ingestion intervals and batch sizes
- Mimics daily operational inflow for demo scenarios
- Seeded initial claims on startup for immediate dashboard population

### 📊 Prediction Capabilities

| Dimension       | Description                                                        |
|-----------------|--------------------------------------------------------------------|
| **WHAT**        | Next activity prediction with confidence scores                    |
| **WHEN**        | Remaining time with confidence intervals                           |
| **HOW**         | Process outcome prediction with calibrated probabilities           |
| **WHY**         | Feature-based explanations with natural language insights (LLM)    |
| **WHAT TO DO**  | Contextual recommendations powered by Fulcrum AI                   |

## Tech Stack

- **Backend**: FastAPI, Python 3.10+, XGBoost, scikit-learn, SQLite
- **Frontend**: React 18, TypeScript, Tailwind CSS, Vite, TanStack Query
- **LLM**: XAI Grok API via LangChain (optional, branded as Fulcrum AI)
- **Deployment**: Docker Compose, Nginx, AWS EC2

---

## Quick Start (Local Development)

### Prerequisites

- Python 3.10+
- Node.js 18+
- npm

### Backend Setup

```bash
cd backend
pip install -r requirements.txt

# Copy environment file and add your API key (optional for LLM features)
cp .env.example .env
# Edit .env and add your XAI_API_KEY if you want LLM-powered features

# Start the server
python -m uvicorn app.main:app --reload --port 8000
```

> **Note**: The `langchain-xai` package is required for LLM features. If you don't need AI enhancements, the system will work with rule-based recommendations.

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### Access the Application

- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/docs

On startup, the backend automatically:
1. Initializes the SQLite database
2. Seeds **15 initial claims** for the dashboard
3. Starts the **auto-ingestion engine** for live claim streaming

---

## API Endpoints

### Claims Dashboard
| Method | Endpoint                         | Description                    |
|--------|----------------------------------|--------------------------------|
| GET    | `/api/claims/`                   | List claims (filter by status/risk) |
| GET    | `/api/claims/{claim_id}`         | Get claim details              |
| GET    | `/api/claims/stats`              | Dashboard KPI statistics       |
| GET    | `/api/claims/feed`               | Live claims feed               |
| POST   | `/api/claims/ingest`             | Trigger manual ingestion       |
| POST   | `/api/claims/ingestion/start`    | Start auto-ingestion           |
| POST   | `/api/claims/ingestion/stop`     | Stop auto-ingestion            |
| GET    | `/api/claims/ingestion/status`   | Ingestion engine status        |

### ML Pipeline
| Method | Endpoint                         | Description                    |
|--------|----------------------------------|--------------------------------|
| POST   | `/api/upload`                    | Upload XES event log           |
| POST   | `/api/split/{log_id}`            | Train/test split               |
| POST   | `/api/train/{log_id}`            | Train XGBoost models           |
| GET    | `/api/evaluate/{model_id}`       | Model evaluation metrics       |
| POST   | `/api/predict/{model_id}`        | Run prediction on events       |

### Simulator
| Method | Endpoint                         | Description                    |
|--------|----------------------------------|--------------------------------|
| GET    | `/api/simulator/{model_id}/traces` | List available traces        |
| POST   | `/api/simulator/{model_id}/load` | Load a trace for simulation    |
| POST   | `/api/simulator/{model_id}/step` | Step forward in simulation     |

---

## Deploy to AWS EC2

### Prerequisites
- AWS Account
- SSH key pair for EC2

### Step 1: Launch EC2 Instance
1. Go to AWS Console → EC2 → Launch Instance
2. Choose **Ubuntu 22.04 LTS** (t2.micro for free tier, t3.small recommended)
3. Configure Security Group:
   - **SSH (22)** — Your IP
   - **HTTP (80)** — Anywhere (0.0.0.0/0)
4. Create or select a key pair
5. Launch and note the **Public IP**

### Step 2: Deploy

#### Option A: Deploy from Local Machine (No GitHub Required)

From your **local machine** (PowerShell / Terminal), use `scp` to copy the project:

```bash
# From your local machine — copy the entire project to EC2
scp -i your-key.pem -r ./predictor-Framework-bestver ubuntu@YOUR_EC2_PUBLIC_IP:~/process-failure-predictor
```

Then SSH in and run the deploy script:

```bash
# Connect to EC2
ssh -i your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# Navigate to project
cd ~/process-failure-predictor

# Run deployment script
chmod +x deploy.sh
./deploy.sh
```

#### Option B: Deploy from GitHub

```bash
# Connect to EC2
ssh -i your-key.pem ubuntu@YOUR_EC2_PUBLIC_IP

# Clone repository
git clone https://github.com/YOUR_USERNAME/process-failure-predictor.git
cd process-failure-predictor

# Run deployment script
chmod +x deploy.sh
./deploy.sh
```

### Step 3: Access Your Demo
Open in browser: `http://YOUR_EC2_PUBLIC_IP`

### Useful Commands on EC2
```bash
sudo docker compose logs -f    # View logs
sudo docker compose down       # Stop
sudo docker compose restart    # Restart
```

---

## Environment Variables

Create a `.env` file in the `backend` directory:

```env
# XAI API Key for LLM features (required for AI enhancements)
# Get your key from: https://console.x.ai/
XAI_API_KEY=your_xai_api_key_here

# LLM Configuration (optional - defaults shown)
LLM_ENABLED=true
LLM_DAILY_LIMIT_USD=10.0
LLM_CACHE_ENABLED=true
```

The LLM integration is optional — the system works fully without it using rule-based recommendations. When enabled, Fulcrum AI provides:
- Natural language explanations of predictions
- Risk narratives for identified issues
- Contextual, actionable recommendations

## Project Structure

```
predictor-Framework/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI route handlers
│   │   │   ├── claims.py     # Claims dashboard endpoints
│   │   │   ├── upload.py     # XES file upload
│   │   │   ├── split.py      # Data splitting
│   │   │   ├── train.py      # Model training
│   │   │   ├── evaluate.py   # Model evaluation
│   │   │   ├── predict.py    # Prediction engine
│   │   │   └── simulator.py  # Step-through simulator
│   │   ├── core/             # Business logic
│   │   │   ├── claims_engine.py    # Claim generation & ingestion
│   │   │   ├── recommendations.py  # LLM recommendation engine
│   │   │   ├── llm_service.py      # LLM service layer
│   │   │   ├── trainer.py          # XGBoost model training
│   │   │   ├── predictor.py        # Multi-dimensional predictor
│   │   │   ├── feature_engineer.py # Feature extraction
│   │   │   └── xes_parser.py       # XES log parser
│   │   ├── database.py       # SQLite database layer
│   │   └── main.py           # FastAPI app entry point
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx   # Live claims dashboard
│   │   │   ├── ClaimDetailPage.tsx # Individual claim view
│   │   │   └── SettingsPage.tsx    # Settings & quick setup
│   │   ├── api/client.ts     # API client
│   │   ├── App.tsx            # App shell with sidebar nav
│   │   └── index.css          # Global styles
│   └── package.json
├── data/samples/              # Sample XES event logs
├── deploy.sh                  # EC2 deployment script
├── docker-compose.yml         # Docker orchestration
└── README.md
```

## Sample Data

Multiple sample XES files are included for testing different domains:
- `data/samples/sample_claims.xes` — Insurance claims process
- `data/samples/sample_loans.xes` — Loan application process
- `data/samples/sample_logistics.xes` — Logistics and delivery process
- `data/samples/sample_manufacturing.xes` — Manufacturing workflow

## License

MIT

---

© 2026 Fulcrum Digital. All rights reserved.
