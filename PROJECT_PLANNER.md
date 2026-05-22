# PROJECT_PLANNER.md - Fashion Demand Forecasting + Business Dashboard

> Version: refined after project decisions
> Dashboard: FastAPI + React/Next.js
> Forecast level: category/subcategory weekly demand
> Project type: personal assignment, competition-ready, real-business oriented
> Chatbot language: English only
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
     category x sub_category x week
     ```
   - Do not prioritize `store_id x product_id x week` at the first stage.
   - Store/product-level forecasting can be a future extension.

3. **Project purpose**
   - Personal assignment, but competition-ready.
   - Code should look professional and explainable.
   - Business storytelling matters as much as technical correctness.

4. **Chatbot**
   - English only.
   - Default behavior:
     - Answer business questions in English.
     - If a user asks in another language, keep the response polite and English-only.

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
|-- .claude/
|   `-- skills/duc/SKILL.md
|-- .sixth/
|   `-- skills/AGENTS.md
|-- data/
|   |-- raw/
|   |   |-- customers.csv
|   |   |-- discounts.csv
|   |   |-- employees.csv
|   |   |-- products.csv
|   |   |-- stores.csv
|   |   `-- transactions.csv
|   `-- processed/
|       |-- customers.parquet
|       |-- discounts.parquet
|       |-- employees.parquet
|       |-- products.parquet
|       |-- stores.parquet
|       `-- transactions.parquet
|-- python_service/
|   |-- clean_data.py
|   |-- inspect_data.py
|   `-- predict.py
|-- cleaning_report.json
|-- fashion_product_catalog.csv
|-- fashion_product_missing_values.csv
|-- fashion_product_report.md
|-- fashion_product_variants.csv
|-- product_report.py
|-- summary_by_category.csv
|-- summary_by_color.csv
`-- summary_by_subcategory.csv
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
|-- AGENTS.md
|-- PROJECT_PLANNER.md
|-- README.md
|-- Makefile
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- configs/
|   |-- paths.yaml
|   |-- data_contracts.yaml
|   |-- model_config.yaml
|   |-- api_config.yaml
|   `-- chatbot_config.yaml
|-- data/
|   |-- raw/
|   |-- processed/
|   |-- marts/
|   `-- poc_data/
|-- reports/
|   |-- tables/
|   |-- figures/
|   |-- metrics/
|   `-- presentation_assets/
|-- models/
|   `-- artifacts/
|-- src/
|   |-- config.py
|   |-- data/
|   |   |-- schemas.py
|   |   |-- validate.py
|   |   |-- clean.py
|   |   |-- removal_audit.py
|   |   |-- build_marts.py
|   |   `-- sample_poc_data.py
|   |-- eda/
|   |   |-- summarize.py
|   |   |-- plots.py
|   |   `-- report.py
|   |-- features/
|   |   |-- calendar.py
|   |   |-- demand.py
|   |   |-- discount.py
|   |   `-- build_features.py
|   |-- models/
|   |   |-- metrics.py
|   |   |-- baselines.py
|   |   |-- backtest.py
|   |   |-- train.py
|   |   |-- predict.py
|   |   `-- registry.py
|   |-- analytics/
|   |   |-- product_insights.py
|   |   |-- discount_lift.py
|   |   |-- price_analysis.py
|   |   `-- business_summary.py
|   |-- chatbot/
|   |   |-- gemini_client.py
|   |   |-- prompts.py
|   |   |-- tools.py
|   |   |-- router.py
|   |   `-- safety.py
|   |-- api/
|   |   |-- main.py
|   |   |-- dependencies.py
|   |   |-- schemas.py
|   |   |-- routes_health.py
|   |   |-- routes_kpis.py
|   |   |-- routes_products.py
|   |   |-- routes_forecast.py
|   |   |-- routes_insights.py
|   |   `-- routes_chatbot.py
|   `-- utils/
|       |-- io.py
|       |-- logging.py
|       `-- dates.py
|-- frontend/
|   |-- package.json
|   |-- next.config.js
|   |-- tsconfig.json
|   |-- .env.example
|   |-- src/
|   |   |-- app/
|   |   |   |-- layout.tsx
|   |   |   |-- page.tsx
|   |   |   |-- products/page.tsx
|   |   |   |-- forecast/page.tsx
|   |   |   |-- insights/page.tsx
|   |   |   `-- chatbot/page.tsx
|   |   |-- components/
|   |   |   |-- KpiCard.tsx
|   |   |   |-- ChartCard.tsx
|   |   |   |-- FilterBar.tsx
|   |   |   `-- LoadingState.tsx
|   |   |-- lib/
|   |   |   |-- api.ts
|   |   |   `-- types.ts
|   |   `-- styles/
|   |       `-- globals.css
|   `-- public/
`-- tests/
    |-- test_validate.py
    |-- test_clean.py
    |-- test_removal_audit.py
    |-- test_marts.py
    |-- test_features.py
    |-- test_metrics.py
    |-- test_baselines.py
    |-- test_api_health.py
    |-- test_api_contracts.py
    `-- test_chatbot_tools.py
```

---

## 3. Main product story

The final project should tell this story:

> This system transforms raw fashion retail transactions into business-ready analytics.
> It shows sales performance, product/category demand, discount impact, and weekly demand forecasts by category/subcategory.
> It provides an English dashboard and Gemini chatbot so small shop owners and distributors can understand what sold well, what demand may look like next, and which categories need attention.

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
M10 Gemini chatbot
M11 Packaging, README, and zip-ready delivery
M12 Repository cleanup and English-only hardening
```

---

# M0 - Codex setup and repo guardrails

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

## 5. Recommended Codex usage

Use one scoped prompt at a time:

```text
Use AGENTS.md and PROJECT_PLANNER.md. Implement M3 only. Keep changes scoped. Add tests. Run relevant checks. Do not build frontend yet.
```

Suggested order:

```text
M0 -> M1 -> M2 -> M3 -> M4 -> M5 -> M6 -> M7 -> M8 -> M9 -> M10 -> M11 -> M12
```

After each milestone:
1. Review diff.
2. Run tests.
3. Commit.
4. Move to next milestone.

---

## 6. Critical project risks

### Risk 1 - Removed transactions are not explained

Current cleaning removes rows through multiple filters and duplicate logic.
The project must create a removal audit before using cleaned data for modeling.

### Risk 2 - Too much data for interactive dashboard

Transactions has more than 6 million processed rows.
The dashboard should call API endpoints that read precomputed marts, not raw data.

### Risk 3 - Forecasting sparse product-level demand

The project now avoids this by forecasting category/subcategory first.

### Risk 4 - Gemini hallucination

Use safe predefined tools and aggregated data only.

### Risk 5 - PII exposure

Customers include sensitive fields.
Dashboard/chatbot must never expose raw name, email, telephone, or exact DOB.

### Risk 6 - Zip file too large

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
- English-only UI and chatbot.
- Gemini chatbot with safe predefined tools.
- Include data in final zip.
- Exclude secrets and heavy dependency folders.
