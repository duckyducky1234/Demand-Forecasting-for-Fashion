# Repository Audit

## Scope

This audit covers the current M1 targets:

- `python_service/clean_data.py`
- `python_service/inspect_data.py`
- `python_service/predict.py`
- `reports/product_report.py`
- `reports/cleaning_report.json`
- `reports/fashion_product_report.md`

Note: the planner snapshot listed `product_report.py`, `cleaning_report.json`, and `fashion_product_report.md` at the repo root. In the current repository they are located under `reports/`.

## Source-of-Truth Rule

- `data/raw/` must be treated as the source of truth.
- `data/processed/` already exists, but it is not yet trusted for downstream modeling or dashboard use.
- Existing processed Parquet files appear to have been produced by `python_service/clean_data.py`, but they still require formal validation and a cleaning audit before they can be treated as reliable inputs.

## Current Files

### `python_service/clean_data.py`

What it does:
- Defines table-specific cleaning functions for `customers`, `discounts`, `employees`, `products`, `stores`, and `transactions`.
- Standardizes column names and trims text values.
- Converts selected fields to numeric, integer, and datetime types.
- Fills missing text fields with placeholders such as `unknown` or `all`.
- Removes duplicate rows with `drop_duplicates()`.
- Processes `transactions.csv` in chunks and removes duplicate rows across chunks using row hashes.
- Writes cleaned outputs to Parquet.
- Writes a JSON cleaning summary report.

Inputs it reads:
- `data/raw/customers.csv`
- `data/raw/discounts.csv`
- `data/raw/employees.csv`
- `data/raw/products.csv`
- `data/raw/stores.csv`
- `data/raw/transactions.csv`

Outputs it creates:
- `data/processed/customers.parquet`
- `data/processed/discounts.parquet`
- `data/processed/employees.parquet`
- `data/processed/products.parquet`
- `data/processed/stores.parquet`
- `data/processed/transactions.parquet`
- `reports/cleaning_report.json`

Logic that should later move into `src/`:
- Shared normalization helpers into `src/data/clean.py` or `src/utils/`.
- Table-specific cleaning functions into `src/data/clean.py`.
- Chunked transaction handling into `src/data/clean.py`.
- Cleaning report generation into `src/data/clean.py`.
- Duplicate-removal audit and reason tracking into `src/data/removal_audit.py`.

Risk / validation concerns:
- `clear_output_folders()` deletes all files in both `data/processed/` and `reports/`, which is unsafe once the repo contains EDA, model, API, or dashboard artifacts.
- `fill_text(df, "invoice_id", "unknown")` is applied before required-column filtering, so missing invoice IDs are converted to `"unknown"` rather than remaining null. That makes missing-key auditing harder and may keep invalid rows.
- The script reports only total removed rows, not removal reasons.
- `drop_duplicates()` and cross-chunk hash deduplication may remove rows without proving they are true business duplicates.
- Numeric defaults such as `discount=0` can blur the difference between missing values and genuine zeros.
- Processed outputs were generated from raw data, but they should not be trusted until the removal audit and validation layers exist.

### `python_service/inspect_data.py`

What it does:
- Reads every CSV file in a provided raw-data directory.
- Produces an in-memory summary for each file: row count, column count, column dtypes, missing-value counts, missing percentages, unique-value counts, and duplicated-row counts.

Inputs it reads:
- All `*.csv` files in a caller-supplied directory, expected to be `data/raw/`.

Outputs it creates:
- No file outputs currently.
- Returns a Python dictionary only.

Logic that should later move into `src/`:
- Basic schema inspection can become part of `src/data/validate.py`.
- Dataset summary generation can feed Markdown/JSON validation reports in `reports/tables/`.

Risk / validation concerns:
- There is no CLI entry point or report-writing path, so the script is incomplete as a reproducible audit tool.
- `pd.read_csv()` is used without chunking, which is risky for very large files like `transactions.csv`.
- It reports duplicates only at full-row level, not at business-key grain such as `invoice_id + line`.

### `python_service/predict.py`

What it does:
- Nothing yet. The file is empty.

Inputs it reads:
- None.

Outputs it creates:
- None.

Logic that should later move into `src/`:
- Future forecasting inference should live in `src/models/predict.py`, not under `python_service/`.

Risk / validation concerns:
- The filename suggests forecasting exists, but there is currently no implementation.
- Any downstream workflow assuming prediction capability would be incorrect.

### `reports/product_report.py`

What it does:
- Loads CSV and Parquet files from a chosen data directory.
- Detects the most likely product-related dataset.
- Normalizes column names and text values.
- Builds a product catalog, variant report, missing-values report, and grouped summary tables.
- Writes multiple CSV report files and a Markdown summary.

Inputs it reads:
- By default all `*.parquet` and `*.csv` files under `data/processed/`.
- It can also read a caller-specified `--data_dir`.

Outputs it creates:
- `reports/fashion_product_catalog.csv`
- `reports/fashion_product_variants.csv`
- `reports/fashion_product_missing_values.csv`
- `reports/summary_by_category.csv`
- `reports/summary_by_subcategory.csv`
- `reports/summary_by_color.csv`
- Additional summary CSVs if matching columns exist, such as gender, size, brand, season, or product performance
- `reports/fashion_product_report.md`

Logic that should later move into `src/`:
- Product-dataset detection into `src/eda/` or `src/analytics/`.
- Reusable report-building logic into `src/eda/summarize.py` and `src/eda/report.py`.
- Output writing should move to structured report paths such as `reports/tables/`.

Risk / validation concerns:
- The default source is `data/processed/`, which is not yet trusted.
- The product file chooser is heuristic-based and may select the wrong file if more datasets are added later.
- The script is report-oriented, not contract-oriented; it does not validate uniqueness, required columns, or whether processed data reflects raw truth correctly.
- If transactions were used as the chosen product-related source in another repo state, counts could mix catalogue and sales data.

### `reports/cleaning_report.json`

What it does:
- Stores the output summary from `python_service/clean_data.py`.
- Records before/after row counts, removed rows, before/after column names, missing-value counts, and output paths.

Inputs it reads:
- None directly. It is a generated artifact.

Outputs it creates:
- None. It is itself an output artifact.

Temporary report status:
- This is a generated operational report, not a durable data contract.
- It should be treated as a temporary cleaning artifact until a formal audit/reporting pipeline exists.

Risk / validation concerns:
- It confirms that `transactions.csv` lost `339,627` rows, but it does not explain why by category.
- It does not prove key uniqueness, date validity quality, or whether imputed values changed meaning.
- It can only be trusted as a high-level log of a past run, not as evidence that `data/processed/` is correct.

### `reports/fashion_product_report.md`

What it does:
- Summarizes the outputs from `reports/product_report.py`.
- Documents the chosen source file, detected columns, row counts, generated report file names, sample product catalogue rows, sample variant rows, and dashboard recommendations.

Inputs it reads:
- None directly. It is a generated artifact based on the output of `reports/product_report.py`.

Outputs it creates:
- None. It is itself a generated report.

Temporary report status:
- This is a generated exploratory report.
- It is useful for understanding the product table shape, but it is not a validated dataset specification.

Risk / validation concerns:
- It identifies `products.csv` as the source, but does not verify whether the upstream cleaned Parquet matches raw input expectations.
- It presents category/subcategory and color examples but does not validate missing-value handling, key uniqueness, or production-cost quality.

## Temporary Report Files

These current report artifacts should be treated as temporary or exploratory outputs rather than trusted pipeline assets:

- `reports/cleaning_report.json`
- `reports/fashion_product_report.md`
- `reports/fashion_product_catalog.csv`
- `reports/fashion_product_variants.csv`
- `reports/fashion_product_missing_values.csv`
- `reports/summary_by_category.csv`
- `reports/summary_by_subcategory.csv`
- `reports/summary_by_color.csv`

## Recommended Migration Into `src/`

Priority logic to move later:

1. `python_service/clean_data.py`
   - Move cleaning helpers and table-specific cleaning to `src/data/clean.py`.
   - Add removal-reason audit in `src/data/removal_audit.py`.

2. `python_service/inspect_data.py`
   - Convert to validation/report generation in `src/data/validate.py`.

3. `reports/product_report.py`
   - Split reusable logic into `src/eda/summarize.py` and `src/eda/report.py`.

4. `python_service/predict.py`
   - Replace with `src/models/predict.py` once the forecasting pipeline exists.

## Data Risks Discovered

- `data/processed/` exists but was produced by a cleaning script that removes rows without reason-level audit.
- The current cleaning path can keep rows with missing invoice IDs by filling them with `"unknown"` before filtering.
- The current cleaning script can delete all files in `reports/` and `data/processed/` if run without `--no-clear`.
- Duplicate handling is aggressive and not yet justified against business keys.
- Existing inspection/report scripts are descriptive, not validating; they do not establish formal trust in processed outputs.
- `predict.py` is empty, so there is no existing forecasting implementation to audit.

## Validation Still Required Before Trusting `data/processed/`

The following must happen before `data/processed/` is treated as trustworthy:

1. Formal raw-to-processed validation against `data/raw/`.
2. Required-column checks for every dataset.
3. Type validation, especially dates and numeric sales fields.
4. Business-key uniqueness checks:
   - transactions: `invoice_id + line`
   - products: `product_id`
   - customers: `customer_id`
   - stores: `store_id`
   - employees: `employee_id`
5. Removal-reason audit for the `339,627` removed transaction rows.
6. Explicit handling and reporting of:
   - invalid dates
   - missing key fields
   - zero or negative quantities
   - negative prices or totals
   - within-file duplicates
   - cross-chunk duplicates
   - rows with multiple failure reasons
7. Confirmation that placeholder fills such as `unknown` and `all` are acceptable for downstream analytics.
8. PII review to ensure customer-level sensitive fields are excluded from marts, dashboard outputs, and chatbot outputs.
