# Fashion Demand Forecasting

English-only retail demand intelligence project for fashion sales analytics, weekly category/subcategory forecasting, a FastAPI backend, a Next.js dashboard, and a Gemini-powered business assistant.

## Project Overview

The project turns raw retail transaction data into business-ready outputs for small shop owners and distributors:

- Sales and demand performance by category, subcategory, time period, and store.
- Discount lift, price, and estimated margin summaries.
- Weekly demand forecasts at the category/subcategory grain.
- Dashboard-ready reports, charts, and model metrics.
- A safe chatbot that answers in English using predefined aggregated tools.

## Architecture

```text
raw data -> validation -> cleaning -> marts -> EDA/business analytics -> forecasting -> API/dashboard/chatbot
```

- Backend: FastAPI in `src/api/`.
- Frontend: Next.js in `frontend/`.
- Data pipeline: `src/data/`, `src/eda/`, `src/analytics/`, `src/features/`, `src/models/`.
- Chatbot: `src/chatbot/`, with Gemini isolated from safe data tools.
- Final artifacts: `data/processed/`, `data/marts/`, `reports/`, and `models/artifacts/`.

## Dataset

Raw data lives in `data/raw/` and should not be edited in place. Final processed Parquet tables live in `data/processed/`; dashboard and chatbot marts live in `data/marts/`.

The forecasting grain is:

```text
category x sub_category x week
```

This project does not provide SKU-level inventory commands. Forecasts are planning signals.

## Setup

Python 3.10+ is recommended.

```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Frontend setup:

```bash
cd frontend
npm install
```

## Environment Variables

Copy the backend example file and set the Gemini key locally:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
copy .env.example .env
```

Required backend variable:

```env
GEMINI_API_KEY=your_key_here
```

Frontend example:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

Do not commit real `.env` files.

## Pipeline Commands

```bash
python -m src.data.validate
python -m src.data.clean
python -m src.data.build_marts
python -m src.eda.report
python -m src.analytics.business_summary
python -m src.models.train
python -m src.models.predict
```

Model retraining is not required for normal dashboard use because final artifacts are already stored under `models/artifacts/` and `reports/metrics/`.

## Backend

Run FastAPI:

```bash
python -m uvicorn src.api.main:app --reload
```

Default API URL:

```text
http://127.0.0.1:8000
```

## Frontend

Run the dashboard:

```bash
cd frontend
npm run dev
```

Build for submission checks:

```bash
cd frontend
npm run build
```

Dashboard pages:

- `/`
- `/products`
- `/forecast`
- `/insights`
- `/chatbot`

## Chatbot Setup

The chatbot answers in English only. It does not execute arbitrary SQL and does not expose raw customer records. It uses safe predefined tools over aggregated artifacts.

Check local Gemini configuration without printing the key:

```bash
python scripts/check_gemini_env.py
```

Expected output is either:

- `GEMINI_API_KEY is configured`
- `GEMINI_API_KEY is missing`

## Model Summary

The current forecasting scope is weekly category/subcategory demand. The stored model metadata selects `seasonal_naive_52` because the ML model did not clearly beat the best baseline under the project selection rule. Metrics are stored in:

- `reports/metrics/baseline_metrics.json`
- `reports/metrics/model_metrics.json`
- `models/artifacts/category_demand_forecast_metadata.json`

## Limitations

- Forecasts are category/subcategory planning signals, not exact SKU or store replenishment commands.
- Discount lift is descriptive association, not causal proof.
- Negative `line_total` transactions are excluded from demand forecasting because they likely represent returns, refunds, or corrections.
- Customer PII is excluded from API and chatbot responses.
- The dashboard and chatbot are English-only.

## Final Submission Zip

No submission zip script is currently present. When creating the final zip manually or with a future script, include:

- `src/`, `frontend/`, `configs/`, `scripts/`, `tests/`
- `data/raw/`, `data/processed/`, `data/marts/`
- `reports/`
- `models/artifacts/`
- `.env.example`
- `frontend/.env.example`

Exclude:

- `.env` and real `*.env` files except examples
- `.git/`
- `.venv/`
- `node_modules/`
- `frontend/.next/`
- `__pycache__/`
- `.pytest_cache/`
- temporary duplicate processed folders
- obsolete debug outputs
