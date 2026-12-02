# AgriSense Intelligence — Smart Agriculture & Crop Intelligence Platform

AgriSense Intelligence is a production-oriented, full-stack agricultural intelligence platform built with **React + Vite + TypeScript + Tailwind CSS + Recharts**, **Django + Django REST Framework + JWT**, **PostgreSQL / SQLite**, and **Scikit-learn / Pandas / NumPy / Pillow / ReportLab**.

## Architecture Overview

- `backend/` — Modular Django REST API (`core` RBAC & Auth, `agriculture` Farmers/Farms/Soil/Weather/Irrigation, `intelligence` ML Inference/Disease CV/Mandi Forecasting/Model Governance).
- `frontend/` — Responsive React SPA inspired by modern agricultural commerce portals with EN / తెలుగు (Telugu) bilingual support, persistent role-based dashboards, and Recharts analytics.
- `ml/` — Modular ML training, evaluation, EDA, cleaning, and runtime inference pipelines (`train_crop_model.py`, `train_yield_model.py`, `train_disease_model.py`, `train_price_forecast.py`).
- `datasets/` — Reproducible Indian agricultural datasets + `prepare_datasets.py`.
- `docs/` — RBAC matrix and ML evaluation reports.

## Local Development Setup

### 1. Environment Configuration
```bash
cp .env.example .env
```
Configure `WEATHER_API_KEY` (OpenWeatherMap) or `AGMARKNET_API_KEY` if available; when omitted, Weather Intelligence operates in a clearly labeled **DEMO MODE** regional seasonal reference.

### 2. Prepare Datasets & Train ML Models
```bash
python ml/train_all.py
```

### 3. Backend Setup & Seed Demo Data
```bash
cd backend
python manage.py makemigrations core agriculture intelligence
python manage.py migrate
python manage.py seed_agrisense
python manage.py test tests -v 2
python manage.py runserver 127.0.0.1:8000
```

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 5. PostgreSQL + Docker Compose Deployment
```bash
docker-compose up --build
```

## Development Demo Accounts (Development Only — Never Use in Production)

| Role | Email | Password |
| :--- | :--- | :--- |
| `SUPER_ADMIN` | `superadmin@agrisense.local` | `AgriSuper@2026` |
| `PLATFORM_ADMIN` | `platformadmin@agrisense.local` | `AgriPlatform@2026` |
| `ML_DATA_ADMIN` | `mldataadmin@agrisense.local` | `AgriML@2026` |
| `AGRONOMIST` | `agronomist@agrisense.local` | `AgriExpert@2026` |
| `FIELD_OFFICER` | `fieldofficer@agrisense.local` | `AgriField@2026` |
| `MARKET_ANALYST` | `marketanalyst@agrisense.local` | `AgriMarket@2026` |
| `FARMER` | `farmer@agrisense.local` | `AgriFarmer@2026` |

## URLs
- **Frontend Application:** `http://127.0.0.1:5180`
- **Backend REST API:** `http://127.0.0.1:8088/api/`
- **Interactive OpenAPI / Swagger Docs:** `http://127.0.0.1:8088/api/docs/`
