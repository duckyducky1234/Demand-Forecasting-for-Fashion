# PROJECT_PLANNER.md — Fashion Demand Forecasting + Business Dashboard

> Version: refined after project decisions  
> Dashboard: FastAPI + React/Next.js  
> Forecast level: category/subcategory weekly demand  
> Project type: personal assignment, competition-ready, real-business oriented  
> Chatbot language: bilingual Vietnamese + English  
> Delivery target: zip package including project code and data

---

## 0. Confirmed project decisions

The project will be implemented with these fixed decisions:

1. **Dashboard architecture**
   - Backend: FastAPI.
   - Frontend: React/Next.js.
   - Streamlit is not the main dashboard target.

2. **Forecasting grain**
   - Primary forecast level:
     ```text
     category × sub_category × week
     ```
   - Do not prioritize `store_id × product_id × week` at the first stage.
   - Store/product-level forecasting can be a future extension.

3. **Project purpose**
   - Personal assignment, but competition-ready.
   - Code should look professional and explainable.
   - Business storytelling matters as much as technical correctness.

4. **Chatbot**
   - Bilingual Vietnamese + English.
   - Default behavior:
     - Answer Vietnamese if the user asks Vietnamese.
     - Answer English if the user asks English.
     - Support mixed bilingual explanation when useful.

5. **Data packaging**
   - Final zip should include data.
   - Use a clean package structure so the evaluator can run the project.
   - Include raw data if allowed by competition/course rules.
   - Also include processed data, marts, reports, model artifacts, and clear run instructions.

6. **Current cleaning code**
   - Current cleaning removes transaction rows through:
     - `drop_duplicates()` in `common_clean`.
     - filtering missing `invoice_id`, `customer_id`, `product_id`, `store_id`, `date`.
     - removing `quantity <= 0`.
     - removing `unit_price < 0`.
     - removing `line_total < 0`.
     - global row-hash duplicate removal across transaction chunks.
   - This means removed rows are not fully explained by the report yet.
   - The project must add a row-removal reason audit before trusting the cleaned transaction table.

---

## 1. Current repository reading

Current observed structure:

```text
.
├── .claude/
│   └── skills/duc/SKILL.md
├── .sixth/
│   └── skills/AGENTS.md
├── data/
│   ├── raw/
│   │   ├── customers.csv
│   │   ├── discounts.csv
│   │   ├── employees.csv
│   │   ├── products.csv
│   │   ├── stores.csv
│   │   └── transactions.csv
│   └── processed/
│       ├── customers.parquet
│       ├── discounts.parquet
│       ├── employees.parquet
│       ├── products.parquet
│       ├── stores.parquet
│       └── transactions.parquet
├── python_service/
│   ├── clean_data.py
│   ├── inspect_data.py
│   └── predict.py
├── cleaning_report.json
├── fashion_product_catalog.csv
├── fashion_product_missing_values.csv
├── fashion_product_report.md
├── fashion_product_variants.csv
├── product_report.py
├── summary_by_category.csv
├── summary_by_color.csv
└── summary_by_subcategory.csv
```

Dataset summary:
- customers: 1,643,306 rows.
- transactions raw: 6,416,827 rows.
- transactions processed: 6,077,200 rows.
- transactions removed: 339,627 rows.
- products: 17,940 rows.
- stores: 35 rows.
- discounts: 181 rows.
- employees: 404 rows.

---

## 2. Final target architecture

Recommended competition-ready structure:

```text
.
├── AGENTS.md
├── PROJECT_PLANNER.md
├── README.md
├── Makefile
├── requirements.txt
├── .env.example
├── .gitignore
├── configs/
│   ├── paths.yaml
│   ├── data_contracts.yaml
│   ├── model_config.yaml
│   ├── api_config.yaml
│   └── chatbot_config.yaml
├── data/
│   ├── raw/
│   ├── processed/
│   ├── marts/
│   └── poc_data/
├── reports/
│   ├── tables/
│   ├── figures/
│   ├── metrics/
│   └── presentation_assets/
├── models/
│   └── artifacts/
├── src/
│   ├── config.py
│   ├── data/
│   │   ├── schemas.py
│   │   ├── validate.py
│   │   ├── clean.py
│   │   ├── removal_audit.py
│   │   ├── build_marts.py
│   │   └── sample_poc_data.py
│   ├── eda/
│   │   ├── summarize.py
│   │   ├── plots.py
│   │   └── report.py
│   ├── features/
│   │   ├── calendar.py
│   │   ├── demand.py
│   │   ├── discount.py
│   │   └── build_features.py
│   ├── models/
│   │   ├── metrics.py
│   │   ├── baselines.py
│   │   ├── backtest.py
│   │   ├── train.py
│   │   ├── predict.py
│   │   └── registry.py
│   ├── analytics/
│   │   ├── product_insights.py
│   │   ├── discount_lift.py
│   │   ├── price_analysis.py
│   │   └── business_summary.py
│   ├── chatbot/
│   │   ├── gemini_client.py
│   │   ├── prompts.py
│   │   ├── tools.py
│   │   ├── router.py
│   │   └── safety.py
│   ├── api/
│   │   ├── main.py
│   │   ├── dependencies.py
│   │   ├── schemas.py
│   │   ├── routes_health.py
│   │   ├── routes_kpis.py
│   │   ├── routes_products.py
│   │   ├── routes_forecast.py
│   │   ├── routes_insights.py
│   │   └── routes_chatbot.py
│   └── utils/
│       ├── io.py
│       ├── logging.py
│       └── dates.py
├── frontend/
│   ├── package.json
│   ├── next.config.js
│   ├── tsconfig.json
│   ├── .env.example
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── products/page.tsx
│   │   │   ├── forecast/page.tsx
│   │   │   ├── insights/page.tsx
│   │   │   └── chatbot/page.tsx
│   │   ├── components/
│   │   │   ├── KpiCard.tsx
│   │   │   ├── ChartCard.tsx
│   │   │   ├── FilterBar.tsx
│   │   │   └── LanguageToggle.tsx
│   │   ├── lib/
│   │   │   ├── api.ts
│   │   │   └── types.ts
│   │   └── styles/
│   │       └── globals.css
│   └── public/
└── tests/
    ├── test_validate.py
    ├── test_clean.py
    ├── test_removal_audit.py
    ├── test_marts.py
    ├── test_features.py
    ├── test_metrics.py
    ├── test_baselines.py
    ├── test_api_health.py
    ├── test_api_contracts.py
    └── test_chatbot_tools.py
```

---

## 3. Main product story

The final project should tell this story:

> This system transforms raw fashion retail transactions into business-ready analytics.  
> It shows sales performance, product/category demand, discount impact, and weekly demand forecasts by category/subcategory.  
> It provides a bilingual dashboard and Gemini chatbot so small shop owners and distributors can understand what sold well, what demand may look like next, and which categories need attention.

Core dashboard sections:
1. Executive Overview.
2. Category/Subcategory Performance.
3. Sales and Discount Insights.
4. Demand Forecasting.
5. AI Business Assistant.

---

## 4. Milestone execution plan

Run these milestones one by one in Codex.  
Do not ask Codex to build the entire project in one prompt.

```text
M0  Codex setup and repo guardrails
M1  Repo audit and dependency setup
M2  Data contracts and validation
M3  Cleaning refactor + transaction removal audit
M4  Category/subcategory analytical marts
M5  EDA and business reports
M6  Category/subcategory forecasting pipeline
M7  Business analytics layer
M8  FastAPI backend
M9  Next.js dashboard frontend
M10 Gemini bilingual chatbot
M11 Packaging, README, and zip-ready delivery
```

---

# M0 — Codex setup and repo guardrails

## Goal

Put instructions where Codex can reliably use them.

## Tasks

1. Move or create root:
   ```text
   AGENTS.md
   PROJECT_PLANNER.md
   ```

2. Keep `.claude/skills/duc/SKILL.md` only for Claude-specific usage.

3. Convert `.sixth/skills/AGENTS.md` content into root `AGENTS.md`, or keep `.sixth` only if that tool requires it.

4. Create Codex skills only if useful:
   ```text
   .agents/skills/fashion-data-quality/SKILL.md
   .agents/skills/category-demand-forecasting/SKILL.md
   .agents/skills/fastapi-next-dashboard/SKILL.md
   .agents/skills/gemini-business-chatbot/SKILL.md
   ```

5. Add:
   ```text
   .env.example
   frontend/.env.example
   .gitignore
   ```

Backend `.env.example`:
```bash
GEMINI_API_KEY=
API_HOST=127.0.0.1
API_PORT=8000
```

Frontend `.env.example`:
```bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

## Acceptance criteria

- Root `AGENTS.md` exists.
- Root `PROJECT_PLANNER.md` exists.
- No real secret is committed.
- Codex knows this is FastAPI + Next.js, not Streamlit.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M0 only. Place Codex guidance at the repo root, add backend/frontend env examples, gitignore, and basic configs. Do not modify data files.
```

---

# M1 — Repo audit and dependency setup

## Goal

Understand existing scripts and prepare the backend/frontend environment.

## Tasks

### M1.1 Audit current scripts

Inspect:
```text
python_service/clean_data.py
python_service/inspect_data.py
python_service/predict.py
product_report.py
cleaning_report.json
fashion_product_report.md
```

Create:
```text
reports/tables/repo_audit.md
```

Include:
- what each script does
- which outputs it creates
- what should be moved into `src/`
- what should be deprecated

### M1.2 Backend dependencies

Create/update:
```text
requirements.txt
```

Recommended backend dependencies:
```text
fastapi
uvicorn[standard]
pandas
numpy
pyarrow
duckdb
scikit-learn
joblib
plotly
pydantic
python-dotenv
google-genai
pytest
httpx
ruff
```

Optional later:
```text
lightgbm
xgboost
statsmodels
```

### M1.3 Frontend setup

Create:
```text
frontend/
```

Recommended:
- Next.js App Router.
- TypeScript.
- Tailwind CSS.
- Recharts or ECharts for charts.
- Optional shadcn/ui for clean components.

Suggested frontend dependencies:
```text
next
react
react-dom
typescript
tailwindcss
recharts
lucide-react
```

### M1.4 Add Makefile

Suggested commands:
```makefile
install-backend:
	python -m pip install -r requirements.txt

run-api:
	python -m uvicorn src.api.main:app --reload

run-frontend:
	cd frontend && npm run dev

validate:
	python -m src.data.validate

clean:
	python -m src.data.clean

marts:
	python -m src.data.build_marts

eda:
	python -m src.eda.report

train:
	python -m src.models.train

predict:
	python -m src.models.predict

test:
	python -m pytest
```

## Acceptance criteria

- Backend dependencies are installable.
- Frontend app can start with `npm run dev`.
- API can start with `make run-api`.
- Existing scripts are documented before refactoring.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M1 only. Audit current scripts, create reports/tables/repo_audit.md, set up backend requirements, initialize a Next.js TypeScript frontend, and add Makefile commands. Do not refactor cleaning yet.
```

---

# M2 — Data contracts and validation

## Goal

Make data quality explicit before building marts or models.

## Modules

Create:
```text
src/data/schemas.py
src/data/validate.py
configs/data_contracts.yaml
tests/test_validate.py
```

## Validation rules

### transactions

Required:
```text
invoice_id
line
customer_id
product_id
size
color
unit_price
quantity
date
discount
line_total
store_id
employee_id
sku
transaction_type
payment_method
invoice_total
year
month
day
weekday
hour
```

Rules:
- `date` parseable.
- `quantity` numeric.
- `unit_price >= 0`.
- `discount >= 0`.
- `line_total >= 0`.
- keys non-null.
- `invoice_id + line` uniqueness should be checked.
- negative/zero quantity should be counted and explained.
- transaction type distribution should be reported.

### products

Required:
```text
product_id
category
sub_category
description_en
color
sizes
production_cost
```

Rules:
- product_id unique.
- production_cost >= 0.
- category/sub_category not null.
- unknown color/sizes rate reported.

### discounts

Required:
```text
start
end
discount
description
category
sub_category
```

Rules:
- start <= end.
- discount numeric.
- category/subcategory can be `all`.

### customers

Rules:
- customer_id unique.
- DOB parseable.
- PII columns are not used in dashboard/chatbot output.

## Outputs

```text
reports/tables/data_validation_report.json
reports/tables/data_validation_report.md
```

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M2 only. Add data contracts and validation for processed Parquet files. Generate JSON/Markdown validation reports. Add tests with small synthetic DataFrames.
```

---

# M3 — Cleaning refactor + transaction removal audit

## Goal

Refactor cleaning and explain row removal.

## Important finding from current code

Current cleaning can remove rows through:
1. Full-row duplicate removal in `common_clean`.
2. Missing required transaction fields:
   ```text
   invoice_id, customer_id, product_id, store_id, date
   ```
3. `quantity <= 0`.
4. `unit_price < 0`.
5. `line_total < 0`.
6. Global duplicate row hash removal across transaction chunks.

This means the current `removed_rows = 339,627` is not enough.  
Codex must create an audit that breaks removed rows into reason categories.

## Modules

Create/refactor:
```text
src/data/clean.py
src/data/removal_audit.py
tests/test_clean.py
tests/test_removal_audit.py
```

## Required audit output

Create:
```text
reports/tables/transactions_removed_rows_audit.json
reports/tables/transactions_removed_rows_audit.md
```

Audit categories:
```text
duplicate_within_chunk_or_file
duplicate_across_chunks
missing_invoice_id
missing_customer_id
missing_product_id
missing_store_id
invalid_date
quantity_zero_or_negative
unit_price_negative
line_total_negative
multiple_reasons
```

Rules:
- Count rows by each reason.
- Also count rows with multiple reasons.
- If possible, keep a small sampled file:
  ```text
  reports/tables/transactions_removed_rows_sample.csv
  ```
- Do not save huge removed-row full data unless needed.

## Cleaning improvements

- Preserve raw files.
- Cleaned files go to `data/processed/`.
- Reports go to `reports/tables/`.
- Do not clear the entire `reports/` directory by default.
- Current `clear_output_folders()` deletes all files in reports; change this behavior to avoid deleting unrelated EDA/model/dashboard outputs.
- Add CLI flags:
  ```bash
  python -m src.data.clean --input data/raw --output data/processed --reports reports/tables
  python -m src.data.clean --audit-removals
  ```

## Acceptance criteria

- Cleaning output remains reproducible.
- Removal reason report exists.
- 339,627 removed rows are explainable or limitations are documented.
- Tests cover duplicate removal, invalid dates, negative/zero values, and missing keys.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M3 only. Refactor the existing cleaning code into src/data/clean.py and add src/data/removal_audit.py. Explain transaction row removals by reason. Do not delete the whole reports directory during cleaning. Add tests.
```

---

# M4 — Category/subcategory analytical marts

## Goal

Build backend-ready tables for EDA, forecasting, API, dashboard, and chatbot.

## Modules

Create:
```text
src/data/build_marts.py
tests/test_marts.py
```

## Mart 1 — `fact_transactions_enriched.parquet`

Grain:
```text
invoice_id × line
```

Join:
- transactions + products + stores.
- Do not include raw customer PII.

Columns:
```text
invoice_id
line
date
week_start
month_start
year
month
weekday
hour
store_id
store_name
city
country
product_id
sku
category
sub_category
size
color
unit_price
quantity
discount
line_total
production_cost
revenue
gross_margin_estimate
discount_flag
transaction_type
payment_method
```

## Mart 2 — `weekly_category_demand.parquet`

Primary modeling grain:
```text
category × sub_category × week_start
```

Columns:
```text
week_start
category
sub_category
quantity
revenue
avg_unit_price
avg_discount
discount_rate
transaction_count
unique_stores
unique_products
unique_customers
gross_margin_estimate
```

## Mart 3 — `monthly_category_demand.parquet`

For dashboard overview:
```text
category × sub_category × month_start
```

## Mart 4 — `dashboard_kpis.parquet`

Columns:
```text
period
period_type
revenue
quantity
orders
avg_order_value
discount_rate
top_category
top_sub_category
gross_margin_estimate
```

## Mart 5 — `chatbot_safe_metrics.json`

Small aggregated JSON:
- no raw names
- no emails
- no telephone
- no DOB
- no raw customer rows

## Acceptance criteria

- Marts build from processed Parquet files.
- Quantity and revenue reconcile against transactions.
- Weekly category/subcategory table is ready for forecasting.
- Tests verify grains and totals.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M4 only. Build category/subcategory marts from processed Parquet files. Create enriched fact, weekly category demand, monthly category demand, dashboard KPIs, and chatbot-safe metrics. Add reconciliation tests.
```

---

# M5 — EDA and competition-ready reports

## Goal

Create business-readable EDA artifacts for a competition/demo.

## Modules

Create:
```text
src/eda/summarize.py
src/eda/plots.py
src/eda/report.py
tests/test_eda_smoke.py
```

## Report sections

1. Dataset overview.
2. Revenue and demand trend.
3. Category/subcategory performance.
4. Color and size performance.
5. Store/city/country performance.
6. Discount behavior.
7. Price and margin overview.
8. Forecast readiness at category/subcategory level.
9. Business insights summary in Vietnamese and English.

## Outputs

```text
reports/tables/eda_summary.json
reports/tables/top_categories.csv
reports/tables/top_subcategories.csv
reports/tables/top_colors.csv
reports/tables/top_sizes.csv
reports/figures/revenue_trend.html
reports/figures/category_performance.html
reports/figures/discount_impact.html
reports/figures/forecast_readiness.html
reports/html/eda_report.html
reports/tables/business_summary_vi_en.md
```

## Acceptance criteria

- EDA report regenerates from marts.
- No customer PII appears.
- Report explains why category/subcategory is the first forecast level.
- Business summary is bilingual.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M5 only. Build EDA and business reports from marts, focused on category/subcategory demand. Save tables, figures, HTML report, and bilingual business summary. Do not expose customer PII.
```

---

# M6 — Category/subcategory forecasting pipeline

## Goal

Build leakage-safe weekly demand forecasts at:

```text
category × sub_category × week_start
```

## Modules

Create:
```text
src/features/calendar.py
src/features/demand.py
src/features/discount.py
src/features/build_features.py
src/models/metrics.py
src/models/baselines.py
src/models/backtest.py
src/models/train.py
src/models/predict.py
src/models/registry.py
tests/test_features.py
tests/test_metrics.py
tests/test_baselines.py
```

## Feature set

Entity keys:
```text
category
sub_category
week_start
```

Target:
```text
quantity
```

Optional secondary:
```text
revenue
```

Calendar features:
```text
year
month
quarter
week_of_year
```

Demand features:
```text
lag_1
lag_2
lag_4
lag_8
rolling_4_mean
rolling_8_mean
rolling_4_std
```

Business features:
```text
avg_unit_price_lag_1
avg_discount_lag_1
discount_rate_lag_1
transaction_count_lag_1
unique_products_lag_1
```

Leakage rules:
- Every demand rolling feature must use shift(1).
- Do not use current or future actual demand as a model feature.
- Current/future discount can be used only if treated as known planned discount. Otherwise use lagged discount features.

## Models

Baseline first:
- naive last week
- 4-week moving average
- seasonal naive if enough history exists

ML model:
- start with scikit-learn HistGradientBoostingRegressor or RandomForestRegressor.
- encode category/subcategory safely.
- add LightGBM/XGBoost only if needed.

## Metrics

Use:
```text
MAE
RMSE
sMAPE
WAPE
MASE
bias
```

Business interpretation:
- model vs baseline
- best/worst categories
- underforecast/overforecast categories
- final recommended default model

## Outputs

```text
data/marts/forecast_features_category_weekly.parquet
reports/metrics/baseline_metrics.json
reports/metrics/model_metrics.json
reports/tables/forecast_vs_actual_category_weekly.csv
reports/tables/next_week_forecast_category_weekly.csv
models/artifacts/category_demand_forecast_model.joblib
models/artifacts/category_demand_forecast_metadata.json
```

## Acceptance criteria

- Forecast works at category/subcategory weekly grain.
- Baseline metrics exist before ML model.
- Model never uses future demand.
- Dashboard/API can read forecast outputs.
- If ML underperforms baseline, baseline remains default.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M6 only. Build leakage-safe category/subcategory weekly demand forecasting. Include baselines, metrics, feature generation, backtesting, model training, and next-week prediction output. Add tests for leakage-safe features and metrics.
```

---

# M7 — Business analytics layer

## Goal

Create business insights for dashboard and chatbot.

## Modules

Create:
```text
src/analytics/product_insights.py
src/analytics/discount_lift.py
src/analytics/price_analysis.py
src/analytics/business_summary.py
tests/test_discount_lift.py
tests/test_product_insights.py
```

## Outputs

```text
reports/tables/category_growth.csv
reports/tables/discount_lift_by_category.csv
reports/tables/price_summary_by_category.csv
reports/tables/reorder_attention_list.csv
reports/tables/business_insights_vi_en.json
```

## Required analytics

1. Category growth:
   - week-over-week growth.
   - month-over-month growth.
   - fast-growing and declining categories.

2. Discount lift:
   - discounted vs non-discounted demand.
   - report as association, not guaranteed causality.

3. Price and margin:
   - average price.
   - margin estimate.
   - price-demand summary.

4. Reorder attention list:
   - because no true inventory/stock table is present, call it:
     ```text
     Demand Attention List
     ```
   - Do not call it exact inventory recommendation unless stock data is added.

## Acceptance criteria

- Outputs are dashboard-ready.
- Insights are bilingual.
- No raw PII.
- Tests cover discount lift and growth logic.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M7 only. Add business analytics for category growth, discount lift, price/margin analysis, and demand attention list. Save bilingual dashboard/chatbot-ready outputs. Add tests.
```

---

# M8 — FastAPI backend

## Goal

Expose clean APIs for the Next.js dashboard and chatbot.

## Modules

Create:
```text
src/api/main.py
src/api/dependencies.py
src/api/schemas.py
src/api/routes_health.py
src/api/routes_kpis.py
src/api/routes_products.py
src/api/routes_forecast.py
src/api/routes_insights.py
src/api/routes_chatbot.py
tests/test_api_health.py
tests/test_api_contracts.py
```

## API design

Base URL:
```text
http://127.0.0.1:8000
```

Endpoints:

```text
GET /health
GET /api/kpis
GET /api/categories/performance
GET /api/categories/trend
GET /api/discounts/lift
GET /api/forecast/summary
GET /api/forecast/next-week
GET /api/insights/business-summary
POST /api/chat
```

Query parameters:
```text
language=vi|en
start_date=YYYY-MM-DD
end_date=YYYY-MM-DD
category=
sub_category=
```

Response principles:
- stable JSON shape
- frontend-friendly names
- include `language`
- include `generated_at`
- include `source_table`
- include graceful error message when artifacts are missing

Example response:
```json
{
  "status": "success",
  "language": "vi",
  "generated_at": "2026-05-11T00:00:00",
  "source_table": "weekly_category_demand.parquet",
  "data": []
}
```

## Backend rules

- API reads marts/reports/model outputs.
- API does not run full cleaning/training on every request.
- Add CORS for frontend local dev.
- Add Pydantic schemas.

## Acceptance criteria

- `GET /health` works.
- KPI and forecast endpoints return JSON.
- Missing artifacts return useful messages.
- Tests cover at least health and response schema.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M8 only. Build FastAPI backend endpoints for KPIs, category performance, trends, discount lift, forecasts, insights, and chat. API must read precomputed marts/reports and must not train models per request. Add tests.
```

---

# M9 — Next.js dashboard frontend

## Goal

Create a polished competition-ready dashboard UI.

## Frontend stack

Use:
- Next.js App Router.
- TypeScript.
- Tailwind CSS.
- Recharts or ECharts.
- lucide-react icons.
- Optional shadcn/ui if already installed.

## Pages

### 1. Home / Executive Overview

Path:
```text
/
```

Components:
- KPI cards.
- revenue trend.
- demand trend.
- top category/subcategory.
- forecast accuracy summary.
- language toggle.

### 2. Category Performance

Path:
```text
/products
```

Focus:
- category and subcategory performance.
- colors/sizes as secondary insights.
- ranking table.
- trend chart.

### 3. Forecast

Path:
```text
/forecast
```

Focus:
- next-week category/subcategory forecast.
- actual vs forecast chart.
- error metrics.
- demand attention list.

### 4. Insights

Path:
```text
/insights
```

Focus:
- discount lift.
- price/margin insights.
- business summary.

### 5. AI Assistant

Path:
```text
/chatbot
```

Focus:
- bilingual chatbot.
- show answer.
- show source metric/table.
- handle missing API key gracefully.

## Components

Create:
```text
frontend/src/components/KpiCard.tsx
frontend/src/components/ChartCard.tsx
frontend/src/components/FilterBar.tsx
frontend/src/components/LanguageToggle.tsx
frontend/src/components/LoadingState.tsx
frontend/src/components/ErrorState.tsx
```

## API client

Create:
```text
frontend/src/lib/api.ts
frontend/src/lib/types.ts
```

Frontend reads:
```text
NEXT_PUBLIC_API_BASE_URL
```

## UI principles

- Clear business language.
- Bilingual labels.
- Good empty states.
- No raw customer PII.
- Responsive layout.
- Charts explain what the user should notice.

## Acceptance criteria

- `npm run dev` starts.
- Frontend can call FastAPI.
- Dashboard shows KPI, category trends, forecasts, insights, and chatbot page.
- Missing backend shows friendly error.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M9 only. Build the Next.js TypeScript dashboard frontend with pages for overview, category performance, forecast, insights, and AI assistant. Connect to FastAPI endpoints through NEXT_PUBLIC_API_BASE_URL. Use bilingual UI labels. Add loading and error states.
```

---

# M10 — Gemini bilingual chatbot

## Goal

Implement Gemini chatbot safely with data-grounded tools.

## Modules

Create:
```text
src/chatbot/gemini_client.py
src/chatbot/prompts.py
src/chatbot/tools.py
src/chatbot/router.py
src/chatbot/safety.py
tests/test_chatbot_tools.py
```

## Chatbot behavior

Language:
- If user writes Vietnamese, answer Vietnamese.
- If user writes English, answer English.
- If mixed, answer bilingual or ask a short clarification.

System behavior:
- Use business language.
- Ground every answer in safe tool outputs.
- Do not invent numbers.
- Mention when data/model is missing.
- Include forecast uncertainty caveats.
- Never expose raw customer PII.

## Safe predefined tools

Create tools like:

```text
get_kpis(language, date_range, filters)
get_category_performance(language, date_range, filters)
get_category_trend(language, category, sub_category)
get_discount_lift(language, category, sub_category)
get_forecast_summary(language, category, sub_category)
get_next_week_forecast(language, filters)
get_business_summary(language)
```

Forbidden:
- unrestricted SQL generated by LLM
- raw customer records
- emails, phone numbers, exact DOB
- secrets/API keys

## API integration

`POST /api/chat` should:
1. Receive user message and language.
2. Route to safe tool(s).
3. Call Gemini with tool output context.
4. Return:
   ```json
   {
     "answer": "...",
     "language": "vi",
     "sources": ["dashboard_kpis.parquet", "forecast_vs_actual_category_weekly.csv"],
     "warnings": []
   }
   ```

## Acceptance criteria

- Tests run without real Gemini API.
- Missing `GEMINI_API_KEY` returns graceful message.
- Chatbot uses safe aggregated data only.
- Bilingual answers work.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M10 only. Add a Gemini bilingual chatbot using safe predefined tools over aggregated marts/reports. Do not allow arbitrary SQL. Do not expose PII. Add mocked tests and integrate POST /api/chat.
```

---

# M11 — Packaging, README, and zip-ready delivery

## Goal

Make the project easy to submit and run from a zip file.

## README must include

1. Project overview.
2. Dataset description.
3. Architecture diagram text.
4. Setup instructions.
5. Backend run instructions.
6. Frontend run instructions.
7. Pipeline run order.
8. Gemini API setup.
9. Forecasting methodology.
10. Privacy/PII note.
11. Known limitations.
12. Competition/demo storyline.

## Required commands

Backend:
```bash
python -m venv .venv
python -m pip install -r requirements.txt
python -m src.data.validate
python -m src.data.clean
python -m src.data.build_marts
python -m src.eda.report
python -m src.features.build_features
python -m src.models.train
python -m src.models.predict
python -m uvicorn src.api.main:app --reload
```

Frontend:
```bash
cd frontend
npm install
npm run dev
```

## Zip package structure

Create a script:
```text
scripts/create_submission_zip.py
```

Recommended zip includes:
```text
AGENTS.md
PROJECT_PLANNER.md
README.md
requirements.txt
Makefile
configs/
src/
frontend/
tests/
data/raw/
data/processed/
data/marts/
reports/
models/artifacts/
.env.example
frontend/.env.example
```

Recommended zip excludes:
```text
.env
.venv/
__pycache__/
.pytest_cache/
node_modules/
frontend/.next/
large temporary logs
```

Because the final package includes data, the script should:
- include raw and processed data
- optionally include marts and model artifacts
- warn about zip size
- never include `.env`

## Final checks

Run:
```bash
python -m pytest
python -m src.data.validate
python -m src.data.build_marts
python -m src.models.predict
python -m uvicorn src.api.main:app --reload
cd frontend && npm run build
```

## Acceptance criteria

- One zip can be submitted.
- Evaluator can understand and run project.
- No API keys included.
- Data included as requested.
- README is clear enough for non-author users.

## Codex prompt

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M11 only. Write README, final run instructions, and create scripts/create_submission_zip.py. The zip must include data but exclude secrets, venv, node_modules, cache files, and build artifacts. Run available checks and document any limitations.
```

---

## 5. Recommended Codex usage

Use one scoped prompt at a time:

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M3 only. Keep changes scoped. Add tests. Run relevant checks. Do not build frontend yet.
```

Suggested order:

```text
M0 → M1 → M2 → M3 → M4 → M5 → M6 → M7 → M8 → M9 → M10 → M11
```

After each milestone:
1. Review diff.
2. Run tests.
3. Commit.
4. Move to next milestone.

---

## 6. Critical project risks

### Risk 1 — Removed transactions are not explained

Current cleaning removes rows through multiple filters and duplicate logic.  
The project must create a removal audit before using cleaned data for modeling.

### Risk 2 — Too much data for interactive dashboard

Transactions has more than 6 million processed rows.  
The dashboard should call API endpoints that read precomputed marts, not raw data.

### Risk 3 — Forecasting sparse product-level demand

The project now avoids this by forecasting category/subcategory first.

### Risk 4 — Gemini hallucination

Use safe predefined tools and aggregated data only.

### Risk 5 — PII exposure

Customers include sensitive fields.  
Dashboard/chatbot must never expose raw name, email, telephone, or exact DOB.

### Risk 6 — Zip file too large

Because final submission includes data, create a zip script and document expected size.  
Exclude virtual environments, node_modules, cache, and build artifacts.

---

## 7. Current default choices unless changed later

- FastAPI backend.
- Next.js App Router frontend.
- TypeScript frontend.
- Tailwind CSS.
- Recharts for charts.
- Category/subcategory weekly forecasting.
- Bilingual Vietnamese/English UI and chatbot.
- Gemini chatbot with safe predefined tools.
- Include data in final zip.
- Exclude secrets and heavy dependency folders.
