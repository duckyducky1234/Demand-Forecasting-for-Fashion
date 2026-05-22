# Repository Cleanup Audit

Generated for M12 cleanup before any file deletion.

## Top-level folders inspected

| Folder | Important contents | Keep for submission | Notes |
|---|---|---:|---|
| `.agents/` | Local Codex skill copy | Yes | Development guidance only; no runtime dependency. |
| `.git/` | Git metadata | No | Excluded from submission packages. |
| `.pytest_cache/` | Pytest cache | No | Temporary generated cache; safe to remove. |
| `.sixth/` | Historical skill/planner copies | No | Development-only duplicate guidance; keep unless packaging excludes it. |
| `configs/` | API, chatbot, data contract, path configs | Yes | `chatbot_config.yaml` still lists Vietnamese support and must be updated. |
| `data/` | `raw/`, `processed/`, `marts/` | Yes | Do not modify `data/raw/` or final `data/processed/`. |
| `frontend/` | Next.js dashboard | Yes | Must remove language toggle, Vietnamese dictionaries, and language query params. |
| `models/` | Forecast model artifact and metadata | Yes | Required by forecast API. |
| `python_service/` | Older scripts from initial project stage | Review | Likely legacy/dead code, but kept because deletion risk is unclear. |
| `reports/` | Tables, metrics, figures, EDA HTML, older root-level reports | Yes | Keep final artifacts; remove caches and clearly duplicated root-level reports only. |
| `scripts/` | Gemini environment checker | Yes | No zip script or final project checker was present at audit time. |
| `src/` | Backend, data pipeline, analytics, chatbot, models | Yes | Must remove bilingual chatbot/API/report references. |
| `tests/` | Python test suite | Yes | Must update bilingual tests to English-only behavior. |

Top-level files inspected: `.env`, `.env.example`, `.gitignore`, `AGENTS.md`, `Makefile`, `PROJECT_PLANNER.md`, `README.md`, `requirements.txt`.

## Important files by folder

### Configs
- `configs/api_config.yaml`
- `configs/chatbot_config.yaml`
- `configs/data_contracts.yaml`
- `configs/paths.yaml`

### Data
- `data/raw/*.csv`: source data, must remain immutable.
- `data/processed/*.parquet`: final selected processed tables, keep.
- `data/marts/*.parquet` and `data/marts/chatbot_safe_metrics.json`: dashboard/API/chatbot marts, keep.

### Backend and pipeline
- `src/api/*.py`: FastAPI routes and response helpers.
- `src/chatbot/*.py`: Gemini client, prompts, router, safety, safe tools.
- `src/analytics/*.py`: business summaries, discount lift, price/product insights.
- `src/data/*.py`: validation, cleaning, marts, removal audit, processed selection.
- `src/eda/*.py`: EDA summaries and reports.
- `src/features/*.py`: leakage-safe feature generation.
- `src/models/*.py`: baselines, metrics, backtest, train/predict, registry.

### Frontend
- Keep pages: `/`, `/products`, `/forecast`, `/insights`, `/chatbot`.
- Keep shared components: `AppShell`, `Navbar`, cards, tables, charts, filters, loading/error/empty states.
- Remove `frontend/src/components/LanguageToggle.tsx` after English-only conversion.
- Simplify `frontend/src/lib/i18n.ts`, `api-hooks.ts`, `api.ts`, `types.ts`, and `formatters.ts`.

### Reports
Required final artifacts to keep:
- `reports/tables/data_validation_report_final_processed.md`
- `reports/tables/data_validation_report_final_processed.json`
- `reports/tables/transactions_removed_rows_audit.md`
- `reports/tables/transactions_removed_rows_audit.json`
- `reports/tables/processed_comparison_report.md`
- `reports/tables/processed_comparison_report.json`
- `reports/tables/processed_final_selection.md`
- `reports/tables/processed_final_selection.json`
- `reports/tables/negative_line_total_business_audit.md`
- `reports/tables/eda_summary.json`
- `reports/tables/forecast_readiness.csv`
- `reports/tables/category_growth.csv`
- `reports/tables/discount_lift_by_category.csv`
- `reports/tables/discount_lift_by_subcategory.csv`
- `reports/tables/price_summary_by_category.csv`
- `reports/tables/price_summary_by_subcategory.csv`
- `reports/tables/demand_attention_list.csv`
- `reports/tables/forecast_vs_actual_category_weekly.csv`
- `reports/tables/next_week_forecast_category_weekly.csv`
- `reports/metrics/baseline_metrics.json`
- `reports/metrics/model_metrics.json`
- `reports/html/eda_report.html`
- `reports/figures/*.html`

## Duplicate or obsolete files

| Path | Classification | Decision |
|---|---|---|
| `reports/cleaning_report.json` | Old root-level duplicate of cleaning output | Remove after audit; final table reports remain. |
| `reports/fashion_product_catalog.csv` | Old root-level exploratory product report | Remove after audit; not referenced by current API/dashboard. |
| `reports/fashion_product_missing_values.csv` | Old root-level exploratory product report | Remove after audit; not referenced by current API/dashboard. |
| `reports/fashion_product_report.md` | Old root-level exploratory product report | Remove after audit; not referenced by current API/dashboard. |
| `reports/fashion_product_variants.csv` | Old root-level exploratory product report | Remove after audit; not referenced by current API/dashboard. |
| `reports/product_report.py` | Old root-level exploratory script | Remove after audit; production code lives under `src/`. |
| `reports/summary_by_category.csv` | Old root-level summary duplicate | Remove after audit; current summary tables are under `reports/tables/`. |
| `reports/summary_by_color.csv` | Old root-level summary duplicate | Remove after audit; current summary tables are under `reports/tables/`. |
| `reports/summary_by_subcategory.csv` | Old root-level summary duplicate | Remove after audit; current summary tables are under `reports/tables/`. |
| `reports/tables/data_validation_report.md/json` | Earlier validation report | Keep for traceability; final processed report is authoritative. |
| `reports/tables/cleaning_report_candidate.json` | Candidate cleaning report | Keep for processed comparison traceability. |
| `reports/tables/business_*_vi_en.*` | Bilingual generated reports | Replaced with English-only names and removed after replacement. |
| `reports/tables/forecast_business_summary_vi_en.md` | Bilingual generated forecast summary | Replace with `forecast_business_summary.md`. |
| `reports/tables/repo_audit.md` | Prior milestone audit | Keep for history. |
| `.sixth/skills/PROJECT_PLANNER.md` | Historical planner duplicate | Keep out of packaging; not edited. |

## Generated files that should remain

- `data/processed/*.parquet`
- `data/marts/*.parquet`
- `data/marts/chatbot_safe_metrics.json`
- `models/artifacts/category_demand_forecast_metadata.json`
- `models/artifacts/category_demand_forecast_model.joblib`
- `reports/metrics/*.json`
- `reports/html/eda_report.html`
- `reports/figures/*.html`
- final report tables listed above.

## Generated files that can be removed

- Python bytecode caches: `src/**/__pycache__/`, `reports/__pycache__/`, `scripts/__pycache__/`.
- `.pytest_cache/`.
- Root-level old reports under `reports/` listed as duplicate or obsolete.
- Temporary duplicate data folders `data/_tmp_processed_candidate/` and `data/processed_v2/` if found. They were not present during this audit.

## Old temporary files

- `__pycache__` folders exist under `src/`, nested source packages, `reports/`, and `scripts/`.
- `.pytest_cache/` exists.
- No `data/_tmp_processed_candidate/` or `data/processed_v2/` directory was present at audit time.

## Dead code modules and duplicate logic

- `python_service/clean_data.py`, `python_service/inspect_data.py`, and `python_service/predict.py` appear to be legacy scripts from the initial project stage. They are not referenced by current tests, API, or frontend. Kept for now because they may be useful historical utilities.
- `frontend/src/components/LanguageToggle.tsx` is dead after English-only conversion and can be removed.
- `frontend/src/lib/i18n.ts` duplicates UI text across `vi` and `en`; it should become English-only.
- API route `language` parameters duplicate behavior that will always be English. Keep ignored/backward-compatible `language` parameters if removing them would create unnecessary contract churn.
- `src/chatbot/prompts.py` and `src/chatbot/router.py` duplicate caveats in Vietnamese and English; convert to English-only.

## Files mentioning Vietnamese or bilingual behavior

- `PROJECT_PLANNER.md`
- `configs/chatbot_config.yaml`
- `src/api/schemas.py`
- `src/api/routes_kpis.py`
- `src/api/routes_categories.py`
- `src/api/routes_forecast.py`
- `src/api/routes_insights.py`
- `src/api/routes_chatbot.py`
- `src/api/dependencies.py`
- `src/chatbot/prompts.py`
- `src/chatbot/router.py`
- `src/chatbot/tools.py`
- `src/analytics/product_insights.py`
- `src/models/train.py`
- `frontend/src/lib/types.ts`
- `frontend/src/lib/api.ts`
- `frontend/src/lib/api-hooks.ts`
- `frontend/src/lib/formatters.ts`
- `frontend/src/lib/i18n.ts`
- `frontend/src/components/LanguageToggle.tsx`
- `frontend/src/components/Navbar.tsx`
- `frontend/src/app/layout.tsx`
- all frontend dashboard pages through `useLanguage()`/`t()`
- tests for chatbot, EDA, API contracts, and product insights.
- generated bilingual reports under `reports/tables/*_vi_en.*`.

## Placeholder text findings

- Legitimate validation placeholder checks exist in `configs/data_contracts.yaml`, `src/data/validate.py`, and `src/data/processed_selection.py`.
- `.env.example` contains placeholder `GEMINI_API_KEY=your_key_here`; this is expected.
- Existing tests use `user@example.com` as synthetic PII test data; safe to keep.
- Chatbot input placeholder currently says users can ask in Vietnamese or English and must be changed.

## Local absolute Windows paths

Generated report JSON/Markdown files contain absolute local Windows paths. These are generated provenance fields, not UI strings. Keep final artifacts but avoid adding new absolute paths in README/UI/API defaults.

Examples:
- `reports/cleaning_report.json`
- `reports/tables/cleaning_report_candidate.json`
- `reports/tables/data_validation_report.json`
- `reports/tables/data_validation_report_final_processed.json`
- `reports/tables/negative_line_total_business_audit.md`
- `reports/tables/processed_comparison_report.json`
- `reports/tables/processed_final_selection.md/json`
- `reports/tables/transactions_removed_rows_audit.md/json`

## Secret scan findings

No secret values are included in this report.

| Path | Line | Redacted preview | Decision |
|---|---:|---|---|
| `.env` | 1 | `GEMINI_API_KEY=[REDACTED]` | Keep local only; `.gitignore` excludes it. |
| `.env.example` | 1 | `GEMINI_API_KEY=[REDACTED]` | Keep as example. |
| `.gitignore` | 1 | `# Secrets and local env` | Keep. |
| `AGENTS.md` | several | Secret-handling guidance only | Keep. |
| `PROJECT_PLANNER.md` | several | Example env and packaging guidance only | Update English-only text only. |
| `README.md` | several | Example env setup only | Rewrite final English README. |

## Files that should be kept for final submission

- Source code: `src/`, `frontend/src/`, `configs/`, `scripts/`, `tests/`, `Makefile`, `requirements.txt`.
- Data: `data/raw/`, `data/processed/`, `data/marts/`.
- Reports: final `reports/tables/`, `reports/metrics/`, `reports/html/`, and `reports/figures/`.
- Model artifacts: `models/artifacts/`.
- Environment examples: `.env.example`, `frontend/.env.example` if present.

## Planned deletions recorded before execution

- Remove Python cache folders under `src/`, `reports/`, and `scripts/`.
- Remove `.pytest_cache/`.
- Remove root-level obsolete exploratory report artifacts under `reports/` listed above.
- Remove `frontend/src/components/LanguageToggle.tsx` after removing references.
- Remove obsolete bilingual generated reports after English-only replacements are created:
  - `reports/tables/business_insights_vi_en.json`
  - `reports/tables/business_insights_vi_en.md`
  - `reports/tables/business_summary_vi_en.md`
  - `reports/tables/forecast_business_summary_vi_en.md`

## Completed deletions

- `.pytest_cache/`
- `src/**/__pycache__/`
- `reports/__pycache__/`
- `scripts/__pycache__/`
- `reports/cleaning_report.json`
- `reports/fashion_product_catalog.csv`
- `reports/fashion_product_missing_values.csv`
- `reports/fashion_product_report.md`
- `reports/fashion_product_variants.csv`
- `reports/product_report.py`
- `reports/summary_by_category.csv`
- `reports/summary_by_color.csv`
- `reports/summary_by_subcategory.csv`
- `reports/tables/business_insights_vi_en.json`
- `reports/tables/business_insights_vi_en.md`
- `reports/tables/business_summary_vi_en.md`
- `reports/tables/forecast_business_summary_vi_en.md`
- `frontend/src/components/LanguageToggle.tsx`

## Backward compatibility notes

- Prefer new English-only report names:
  - `reports/tables/business_insights.json`
  - `reports/tables/business_insights.md`
  - `reports/tables/business_summary.md`
  - `reports/tables/forecast_business_summary.md`
- Backend readers now use the English-only file names.
- Existing API response shape keeps a `language` field set to `en` for compatibility. Legacy chat request language inputs are accepted but ignored.
