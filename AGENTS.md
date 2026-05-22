# AGENTS.md

## 1. Project mission

This repository is a Python data/AI project for retail demand intelligence.

The goal is to help small shop owners and distributors understand:
- Sales performance by product, store, customer segment, and time period.
- Product demand trends and seasonality.
- Price behavior, promotion effects, and popular products.
- Forecasted demand versus actual demand.
- Business-friendly charts and dashboard insights.
- A Gemini-powered chatbot that answers questions using project data and dashboard outputs.

Codex must optimize for correctness, reproducibility, data-leakage prevention, readable code, and business usefulness.

---

## 2. How Codex should work in this repo

Before editing:
1. Read this file.
2. Inspect the repo structure, `README.md`, `pyproject.toml` / `requirements.txt`, existing `src/`, `tests/`, `configs/`, and notebooks if present.
3. Identify the exact module affected by the task.
4. Make a short implementation plan internally before changing files.
5. Prefer small, safe changes over broad rewrites.

While editing:
- Do not rewrite unrelated modules.
- Do not delete existing logic unless clearly broken and explained.
- Preserve existing public function names and CLI commands unless the task explicitly asks for refactoring.
- Keep raw data immutable.
- Never commit API keys, `.env`, credentials, tokens, private datasets, or generated heavy files.
- Use `pathlib.Path` for paths.
- Keep code cross-platform: it should work on Windows, macOS, and Linux.
- Prefer deterministic outputs: set random seeds where relevant.
- Add or update tests when changing behavior.
- Add logs for pipeline stages, but avoid noisy logs inside tight loops.
- Update docs when adding a new command, module, config option, or dashboard page.

After editing:
1. Run the most relevant checks available in the repo.
2. Summarize:
   - What changed.
   - Where it changed.
   - Why it was needed.
   - What validation was run.
   - Any remaining risks or TODOs.

---

## 3. Expected project structure

Prefer this structure unless the repo already has a strong existing convention:

```text
.
|-- AGENTS.md
|-- README.md
|-- requirements.txt / pyproject.toml
|-- configs/
|   |-- paths.yaml
|   |-- model_config.yaml
|   `-- dashboard_config.yaml
|-- data/
|   |-- raw/          # immutable source data, do not edit in place
|   |-- poc_data/     # small sample data for fast testing / demos
|   |-- interim/      # temporary transformed data
|   `-- processed/    # final modeling-ready data
|-- notebooks/
|   |-- 01_eda.ipynb
|   |-- 02_feature_engineering.ipynb
|   `-- 03_model_experiments.ipynb
|-- src/
|   |-- data/
|   |   |-- ingest.py
|   |   |-- clean.py
|   |   |-- validate.py
|   |   `-- build_master_table.py
|   |-- features/
|   |   |-- calendar_features.py
|   |   |-- lag_features.py
|   |   `-- price_promo_features.py
|   |-- models/
|   |   |-- baseline.py
|   |   |-- train_forecast.py
|   |   |-- predict.py
|   |   `-- evaluate.py
|   |-- analytics/
|   |   |-- price_elasticity.py
|   |   |-- promotion_lift.py
|   |   `-- product_insights.py
|   |-- dashboard/
|   |   |-- app.py
|   |   |-- pages/
|   |   `-- components/
|   |-- chatbot/
|   |   |-- gemini_client.py
|   |   |-- tools.py
|   |   `-- prompts.py
|   `-- utils/
|       |-- paths.py
|       |-- logging.py
|       `-- metrics.py
|-- reports/
|   |-- figures/
|   `-- metrics/
|-- models/
|   `-- artifacts/
`-- tests/
    |-- test_data_validation.py
    |-- test_features.py
    |-- test_metrics.py
    |-- test_forecast_pipeline.py
    `-- test_chatbot_tools.py
```

If the repo already uses names like `my-data-project/`, `src/w4/`, `data/processed/dunnhumby.duckdb`, or `features.weekly_store_sku`, keep the existing structure and extend it consistently instead of creating a parallel architecture.

---

## 4. Data contract

The main modeling table should represent a clear grain, preferably:

```text
store_id x product_id/item_id x date/week
```

Minimum useful columns:
- `date` or `week_no`
- `store_id`
- `product_id` or `item_id`
- `units` / `quantity_sold` / `sales`
- `price` / `avg_net_price` / `avg_gross_price`
- `promo_flag` or promotion columns such as `promo_display`, `promo_mailer`
- optional: `stockout_flag`, `inventory`, `category`, `brand`, `customer_segment`, `region`

Rules:
- Convert date columns to datetime as early as possible.
- Sort by entity keys and time before generating lag/rolling features.
- Validate uniqueness at the chosen grain.
- Keep negative sales, impossible prices, duplicated rows, and missing keys out of the modeling table unless there is a documented reason.
- Keep a small `data/poc_data/` sample so tests and Codex validation can run quickly without heavy datasets.
- Prefer Parquet or DuckDB for processed analytical tables when data becomes large.
- Do not load huge datasets into memory if a DuckDB/SQL/filter-first solution is available.

---

## 5. Data pipeline rules

Use this flow:

```text
raw data
-> schema validation
-> cleaning
-> master table
-> feature engineering
-> train/validation/test split
-> baseline model
-> advanced model
-> evaluation
-> reports/dashboard/chatbot
```

### Raw data
- Never overwrite files in `data/raw/`.
- Any cleaned or transformed output must go to `data/interim/` or `data/processed/`.
- Record assumptions in README or module docstrings.

### Validation
Add validation for:
- Required columns.
- Data types.
- Missing values in keys and target.
- Duplicate rows at the modeling grain.
- Non-negative demand.
- Valid date ranges.
- Price greater than zero when used for elasticity.
- Promotion flags encoded consistently as 0/1 or documented categorical values.

### Cleaning
- Use explicit, testable functions.
- Avoid hidden notebook-only cleaning logic.
- Write reusable cleaning code in `src/data/clean.py`.
- Handle missing values based on business meaning, not only statistical convenience.

---

## 6. EDA requirements

When Codex creates or updates EDA code, include these checks:

1. Dataset shape, schema, and date range.
2. Missing values and duplicated keys.
3. Sales/demand distribution.
4. Top products by units and revenue.
5. Store-level and product-level demand trends.
6. Weekly/monthly seasonality.
7. Price distribution and price changes over time.
8. Promotion frequency and demand during promotions.
9. Stockout or zero-sales patterns if available.
10. Outlier detection for extreme price, demand, and revenue.

EDA outputs should be saved to:
- `reports/figures/`
- `reports/metrics/`
- or dashboard-ready processed tables.

Do not leave important EDA logic only inside notebooks. Convert reusable logic into modules.

---

## 7. Feature engineering rules

Time-series features must be leakage-safe.

Correct pattern:
```python
df = df.sort_values(["store_id", "product_id", "date"])
df["lag_1"] = df.groupby(["store_id", "product_id"])["units"].shift(1)
df["rolling_4_mean"] = (
    df.groupby(["store_id", "product_id"])["units"]
      .shift(1)
      .rolling(4)
      .mean()
      .reset_index(level=[0, 1], drop=True)
)
```

Rules:
- Always shift target before rolling.
- Never use future demand, future price, future promotion, or future inventory in training features unless the feature is genuinely known at forecast time.
- Include calendar features: week, month, quarter, year, holiday flags if available.
- Include product/store/category aggregates only if computed using past data.
- Document whether each feature is known at prediction time.

---

## 8. Forecasting rules

Start simple, then improve.

Required baseline models:
- Naive forecast: previous period demand.
- Seasonal naive forecast: same week/day from prior season if applicable.
- Moving average baseline.

Advanced models:
- LightGBM or XGBoost for tabular time-series forecasting.
- Optional: ARIMA / pmdarima / Prophet only when the data grain and time coverage make sense.
- Optional: quantile models for uncertainty intervals.

Evaluation:
- Use time-based split, not random split.
- Prefer rolling-origin backtesting when possible.
- Primary metrics: sMAPE and MASE.
- Secondary metrics: MAE, RMSE, WAPE/MAPE where appropriate.
- Compare every advanced model against the baseline.
- Save evaluation outputs in `reports/metrics/`.
- Save trained model artifacts in `models/artifacts/`.

Do not claim a model is good just because one metric improved. Explain business meaning:
- Which products/stores improved?
- Which segments failed?
- Is the error acceptable for inventory decisions?
- Does the model under-forecast high-demand periods?

---

## 9. Price elasticity and promotion lift rules

### Price elasticity

Preferred approach:
- Use log-log regression when the data supports it.
- Use robust standard errors.
- Control for product/store/time effects when possible.
- Avoid interpreting correlation as pure causality unless the design supports it.

Example target:
```text
log1p(units)
```

Example regressors:
```text
log(price), promo_display, promo_mailer, product/store fixed effects, time fixed effects
```

For the existing Dunnhumby-style workflow, preserve patterns like:
- `data/processed/dunnhumby.duckdb`
- `features.weekly_store_sku`
- `y = log1p(units)`
- `promo_display`, `promo_mailer`
- `C(store_id)`, `C(week_no)`
- robust standard errors such as `cov_type="HC1"`

### Promotion lift

Promotion lift should compare actual demand during promotions against a credible baseline.

Acceptable methods:
- Baseline vs actual demand.
- Regression with promotion indicators.
- Difference-in-differences if treatment/control groups and pre/post periods exist.
- CausalImpact-style analysis only when assumptions and time windows are reasonable.

Always report:
- Absolute lift.
- Percentage lift.
- Confidence/uncertainty if available.
- Caveats about causality.
- Business interpretation.

---

## 10. Dashboard rules

Dashboard users are small shop owners and distributors, so prioritize clarity over technical complexity.

Dashboard should include:
- KPI cards: revenue, units sold, average price, top product, forecast error.
- Product ranking by units/revenue.
- Demand trend by product/store/category.
- Actual vs forecast chart.
- Promotion impact chart.
- Price vs demand chart.
- Filters for date range, store, product, category.
- Clear explanation labels in business language.

Engineering rules:
- Keep dashboard data loading separate from chart rendering.
- Cache expensive data loads and model inference.
- Avoid recomputing full pipelines on every dashboard refresh.
- Keep chart functions small and reusable.
- Provide graceful error messages when data/model artifacts are missing.

---

## 11. Gemini chatbot rules

The chatbot should help users ask business questions about the data, dashboard, and forecasts.

Use cases:
- "Which products sold best this week?"
- "Which product has increasing demand?"
- "Why did forecast error increase?"
- "Which promoted products had the highest lift?"
- "What should I restock next week?"

Architecture:
- Keep Gemini API code isolated in `src/chatbot/gemini_client.py`.
- Keep tool/function definitions in `src/chatbot/tools.py`.
- Keep prompt templates in `src/chatbot/prompts.py`.
- Do not let the model generate unrestricted SQL and execute it directly.
- Use safe predefined query functions for metrics, rankings, forecasts, and chart summaries.
- Return answers grounded in actual data.
- Include caveats when data is missing or forecast confidence is weak.

Security:
- Read Gemini API keys from environment variables only.
- Never hardcode keys.
- Never print secrets in logs.
- Do not send private/raw customer data to Gemini unless explicitly allowed and anonymized.
- Aggregate customer-level data before chatbot use when possible.

Recommended environment variable:
```bash
GEMINI_API_KEY=...
```

---

## 12. Code quality rules

Python:
- Use Python 3.10+.
- Prefer type hints for public functions.
- Use `dataclasses` or Pydantic-style config objects when helpful.
- Keep functions small and testable.
- Avoid global mutable state.
- Avoid notebook-only production logic.
- Use `logging`, not `print`, in pipeline modules.
- Use `print` only for CLI user-facing messages.
- Use `pathlib.Path`, not string path concatenation.
- Keep imports clean and grouped.
- Prefer vectorized pandas/Polars/DuckDB operations over slow row loops.

Dependencies:
- Do not add heavy dependencies unless needed.
- Prefer existing dependencies already in the repo.
- If adding a dependency, update `requirements.txt` or `pyproject.toml`.
- Explain why the dependency is necessary.

Testing:
- Unit test metric functions.
- Unit test feature generation for leakage safety.
- Unit test validation rules.
- Add smoke tests for pipeline commands.
- Add dashboard import smoke tests if dashboard code exists.
- Add chatbot tool tests without calling the real Gemini API.

---

## 13. Recommended commands

Use the commands that match the repo. If a command does not exist, inspect the repo and choose the closest equivalent.

Setup:
```bash
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Quality checks:
```bash
python -m pytest
python -m ruff check .
python -m ruff format .
python -m black .
```

Pipeline examples:
```bash
python -m src.data.ingest
python -m src.data.clean
python -m src.data.build_master_table
python -m src.models.train_forecast
python -m src.models.evaluate
```

Dashboard:
```bash
python -m streamlit run src/dashboard/app.py
```

When the repo has a Makefile, prefer:
```bash
make data
make train
make test
make dashboard
```

Note: this project's planned dashboard stack is FastAPI + Next.js. Treat the Streamlit command above as generic legacy guidance, not the target architecture for this repository.

---

## 14. Definition of done

A task is done only when:
- The code runs or the limitation is clearly documented.
- Relevant tests/checks pass, or failures are explained.
- The change is scoped and does not introduce unrelated rewrites.
- Data leakage has been considered for modeling changes.
- Raw data remains untouched.
- New outputs are saved in the correct folders.
- README/config/docs are updated when the user-facing workflow changes.
- The final response explains what changed, where, why, and how it was validated.

---

## 15. Codex task templates

Use these templates when asking Codex to perform work.

### Data cleaning task

```text
Use AGENTS.md. Inspect the current data pipeline first. Implement or improve the cleaning step for the retail demand dataset. Preserve raw data. Validate required columns, date types, duplicate grain keys, negative demand, invalid prices, and missing target values. Save cleaned output to data/processed or the existing processed-data location. Add tests and report what changed.
```

### EDA task

```text
Use AGENTS.md. Build an EDA module/notebook for the retail demand dataset. Include schema summary, missing values, duplicates, demand trends, top products, price distribution, promotion analysis, and actual-vs-forecast readiness checks. Save reusable logic in src, figures in reports/figures, and metrics in reports/metrics.
```

### Forecasting task

```text
Use AGENTS.md. Implement leakage-safe demand forecasting. Create baseline models first, then LightGBM/XGBoost if dependencies exist. Use time-based split or rolling-origin backtest. Use sMAPE and MASE as primary metrics. Save model artifacts and evaluation reports. Add tests for metrics and leakage-safe features.
```

### Price and promotion task

```text
Use AGENTS.md. Implement price elasticity and promotion lift analysis. Use log-log regression or a clearly justified alternative. Add robust standard errors and fixed effects if the dataset supports them. Compute absolute and percentage lift. Save business-readable outputs and charts. Clearly separate correlation from causality.
```

### Dashboard task

```text
Use AGENTS.md. Build or improve the dashboard for small shop owners/distributors. Add KPI cards, product ranking, demand trend, actual-vs-forecast chart, promotion lift chart, and filters. Keep data loading cached and separate from chart rendering. Add graceful error handling for missing artifacts.
```

### Gemini chatbot task

```text
Use AGENTS.md. Add a Gemini chatbot module that answers business questions using safe predefined data tools. Keep API keys in environment variables. Do not execute unrestricted model-generated SQL. Add mocked tests for chatbot tools without calling the real API.
```

---

## 16. Future Codex Skills to create

If tasks become repetitive, split this file into project-specific Codex skills under `.agents/skills/`.

Recommended skill folders:

```text
.agents/skills/retail-eda/SKILL.md
.agents/skills/demand-forecasting/SKILL.md
.agents/skills/price-promo-analytics/SKILL.md
.agents/skills/retail-dashboard/SKILL.md
.agents/skills/gemini-business-chatbot/SKILL.md
.agents/skills/repo-qa-review/SKILL.md
```

Each `SKILL.md` should have YAML frontmatter:

```markdown
---
name: demand-forecasting
description: Use when implementing or reviewing leakage-safe retail demand forecasting, time-based validation, baseline models, LightGBM/XGBoost models, and forecast metrics such as sMAPE and MASE.
---

# Demand Forecasting Skill

Follow the workflow and rules from AGENTS.md.
```

Skill descriptions should be concise, explicit, and include trigger words so Codex can choose the right skill automatically.

---

## 17. Source-informed design notes

This file follows these principles:
- `AGENTS.md` gives coding agents durable project guidance.
- Agent Skills are better for reusable task-specific workflows.
- Data science repos should separate raw, interim, and processed data.
- Time-series forecasting must use time-aware validation.
- Dashboard code should cache expensive data/model operations.
- Gemini chatbot tools should be isolated, grounded in project data, and protected from unrestricted tool execution.
