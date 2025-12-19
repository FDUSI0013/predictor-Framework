# 🧠 Enterprise Process Failure Predictor – MVP

This repository contains a **Python + Streamlit MVP application** that demonstrates an **AI-driven Process Failure Prediction Framework**.  
The app simulates real-time risk prediction, parallel failure analysis, dashboards, and a feedback loop using synthetic or uploaded workflow data.

---

## 🚀 Key Capabilities

- Generate synthetic enterprise workflow data (demo-ready)
- Upload CSV-based workflow datasets
- Train an ML model (Random Forest) for failure prediction
- Real-time failure probability & risk scoring
- Parallel risk analysis:
  - Documentation
  - Data Quality
  - Compliance
  - Resources
  - Patterns / Behaviour
- Actionable recommendations
- Batch analytics dashboard
- Feedback loop for continuous improvement

---

## 📦 Prerequisites

- Python **3.9 or higher**
- pip (Python package manager)

---

## ⚙️ Setup & Installation

### 1️) (Optional but Recommended) Create Virtual Environment

python -m venv venv

Activate:

Windows:-
venv\Scripts\activate


Mac / Linux:-
source venv/bin/activate


### 2) Install Dependencies

pip install -r requirements.txt
▶️ Run the Application

streamlit run MVP.py

The application will open in your browser at:

http://localhost:8501

### 3)  🎯 Demo Flow (End-to-End)

#### Step 1 – Data Setup
Go to Tab 1: Data Setup

Click Generate Demo Data (Synthetic)

Click Train / Refresh Prediction Model

👉 Simulates data ingestion and ML model training.

#### Step 2 – Real-Time Prediction
Go to Tab 2: Real-Time Prediction

Select a workflow using the slider

Adjust inputs (documents missing, compliance flags, resource load, etc.)

Click Run Prediction

👉 Shows:

Failure probability

Aggregated risk score

Risk priority (LOW → CRITICAL)

Parallel failure analysis

Recommended actions

#### Step 3 – Dashboard
Open Tab 3: Dashboard

View portfolio-level KPIs and risk distribution

👉 Ideal for operational and leadership demos.

#### Step 4 – Feedback & Learning
Open Tab 4: Feedback & Learning

Log actual outcomes for predictions

View live feedback KPIs

👉 Demonstrates continuous improvement loop.

## 📁 CSV Input Format (If Uploading Data)
#### Expected columns (auto-mapped if similar names exist):

nginx

Copy code

channel

amount

docs_missing

invalid_fields

compliance_flags

resource_load

past_failures

processing_time_minutes

priority

will_fail


#### 📝 Notes

This is a fully local MVP / POC


No cloud, Docker, or external services required


Designed for enterprise demos and presentations
