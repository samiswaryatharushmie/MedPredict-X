# 🩺 MedPredict AI (v1): Clinical Diagnostic & Healthcare Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.103+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Angular](https://img.shields.io/badge/Angular-18+-DD0031.svg?logo=angular&logoColor=white)](https://angular.dev/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.4+-F7931E.svg?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Ollama](https://img.shields.io/badge/Ollama-Llama_3-000000.svg?logo=ollama&logoColor=white)](https://ollama.ai/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An end-to-end, clinical-grade AI platform that predicts diabetes risk from real-time patient vitals, explains feature contributors against healthy reference ranges, prescribes personalized lifestyle & clinical action plans, and bridges to a local **Llama 3 AI Assistant** for real-time consultation.

---

## 🌟 Key Features

### 1. Neural Analysis & Diagnostic Engine
- **Random Forest Classifier:** Trained on clinical datasets with feature normalization and clinical validation.
- **Biomarkers Evaluated:** Fasting Glucose, Blood Pressure, BMI, Insulin, Age, Pregnancies, Skinfold Thickness, and Pedigree Function.
- **Probability Scoring:** Returns calibrated diabetes risk probability (`0.0% – 100.0%`) and categorizes into **Low**, **Moderate**, or **High Risk Tiers**.

### 2. "Predict -> Explain -> Recommend" Architecture
- **Key Risk Contributors:** Directly compares each patient vital against healthy clinical reference ranges (e.g., Fasting Glucose `< 100 mg/dL`, BMI `18.5 – 24.9 kg/m²`, BP `< 120 mm Hg`) and calculates normalized risk impact weights.
- **Personalized Action Plan:** Automatically prescribes target glucose reduction, target BMI reduction goals, low-glycemic dietary protocols, aerobic/resistance exercise targets, and physician HbA1c testing schedules.

### 3. Local Ollama Llama 3 AI Assistant Bridge
- **Context-Aware System Prompt:** Injects patient vitals, risk tier, and predicted probabilities into the prompt for tailored clinical dialogue.
- **Zero-Latency Fallback Engine:** If the local Ollama daemon is offline or times out, an intelligent clinical fallback engine instantly produces structured, formatted clinical guidance with medical disclaimers—ensuring the UI never hangs during demos.

### 4. Admin Clinical History & Research Portal
- **Real-Time Database Sync:** All patient evaluations are automatically committed to SQLite (`clinical_records.db`) and queryable via `/api/history`.
- **Llama 3 Literature Research:** Allows researchers and clinicians to query academic literature on endocrinology and metabolic syndromes.

---

## 🏗️ Architecture & Project Structure

```
MedPredict-X/
├── backend/
│   ├── app/
│   │   └── main.py              # Application entrypoint
│   ├── main.py                  # FastAPI REST API & Clinical Engines
│   ├── requirements.txt         # Pinned backend dependencies
│   └── venv/                    # Python virtual environment
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── patient-view/    # Patient portal & AI diagnostic view
│   │   │   ├── admin-view/      # Admin history & research view
│   │   │   ├── services/        # Angular singleton services
│   │   │   ├── app.routes.ts    # Client-side routing
│   │   │   └── app.config.ts    # Zoneless change detection config
│   │   └── styles.css           # Glassmorphism design system
│   ├── angular.json             # Angular workspace configuration
│   └── package.json             # Frontend NPM dependencies
├── ml/
│   ├── brain_v2.pkl             # Serialized Random Forest model
│   ├── diabetes_model.pkl       # Baseline model artifact
│   ├── diabetes.csv             # Pima Indians Diabetes Dataset
│   ├── train_model.py           # Training & evaluation pipeline
│   └── data_pipeline.py         # ETL pipeline
├── database/
│   └── clinical_records.db      # SQLite clinical patient history database
├── main.py                      # Root convenience runner
└── README.md
```

---

## 🚀 Quickstart Guide

### Prerequisites
- **Python 3.10+** (tested on Python 3.11, 3.12, 3.14)
- **Node.js 18+** & **NPM**
- *(Optional)* **Ollama** with `llama3` pulled (`ollama run llama3`)

---

### Step 1: Start the Python Backend

```bash
# Navigate to the repository root or backend directory
cd backend

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies (if not already installed)
pip install -r requirements.txt

# Start the FastAPI server
uvicorn main:app --reload --port 8000
```

The backend API will start at:
👉 `http://127.0.0.1:8000` (Interactive Swagger Docs: `http://127.0.0.1:8000/docs`)

---

### Step 2: Start the Angular Frontend

```bash
# Open a new terminal and navigate to frontend
cd frontend

# Install dependencies (if needed)
npm install

# Start the Angular development server
npx ng serve --open
```

The frontend application will launch at:
👉 `http://localhost:4200`

---

## 📡 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Service health status and model availability |
| `GET` | `/api/health` | Comprehensive health check |
| `POST` | `/api/predict` | Runs neural model inference, risk breakdown & action plan |
| `GET` | `/api/history` | Fetches historical patient predictions for Admin Dashboard |
| `POST` | `/api/chat` | Virtual clinical assistant (Ollama Llama 3 + instant fallback) |
| `POST` | `/api/admin/research` | Academic literature research assistant |

---

## 🧪 Testing

### Backend Unit & Integration Tests:
```bash
python -c "from starlette.testclient import TestClient; from backend.main import app; c = TestClient(app); print(c.get('/api/health').json())"
```

### Frontend Build Test:
```bash
cd frontend
npx ng build
```

---

## 📄 License
This project is open-source under the [MIT License](LICENSE).
