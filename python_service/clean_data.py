import argparse
import json
import re
import shutil
from pathlib import Path
from typing import Callable, Dict

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


# =========================================================
# PATH CONFIG
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"


# =========================================================
# BASIC HELPERS
# =========================================================

def standardize_column_name(column_name: str) -> str:
    column_name = str(column_name).strip().lower()
    column_name = re.sub(r"[^a-z0-9]+", "_", column_name)
    column_name = re.sub(r"_+", "_", column_name)
    return column_name.strip("_")


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [standardize_column_name(col) for col in df.columns]
    return df


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    missing_like_values = {
        "": pd.NA,
        "nan": pd.NA,
        "none": pd.NA,
        "null": pd.NA,
        "n/a": pd.NA,
        "na": pd.NA,
        "N/A": pd.NA,
        "NULL": pd.NA,
    }

    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
        df[col] = df[col].replace(missing_like_values)

    return df


def to_datetime(df: pd.DataFrame, col: str) -> pd.DataFrame:
    df = df.copy()

    if col in df.columns:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    return df


def to_numeric(df: pd.DataFrame, col: str, default=None) -> pd.DataFrame:
    df = df.copy()

    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

        if default is not None:
            df[col] = df[col].fillna(default)

    return df


def to_integer(df: pd.DataFrame, col: str) -> pd.DataFrame:
    df = df.copy()

    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    return df


def fill_text(df: pd.DataFrame, col: str, value: str = "unknown") -> pd.DataFrame:
    df = df.copy()

    if col in df.columns:
        df[col] = df[col].fillna(value).astype("string").str.lower().str.strip()

    return df


def lower_text(df: pd.DataFrame, col: str) -> pd.DataFrame:
    df = df.copy()

    if col in df.columns:
        df[col] = df[col].astype("string").str.lower().str.strip()

    return df


def common_clean(df: pd.DataFrame) -> pd.DataFrame:
    df = standardize_columns(df)
    df = clean_text_columns(df)
    df = df.drop_duplicates()
    return df


# =========================================================
# TABLE-SPECIFIC CLEANING FUNCTIONS
# =========================================================

def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = common_clean(df)

    df = to_integer(df, "customer_id")
    df = to_datetime(df, "date_of_birth")

    df = lower_text(df, "email")
    df = lower_text(df, "gender")
    df = fill_text(df, "job_title", "unknown")

    if "telephone" in df.columns:
        df["telephone"] = (
            df["telephone"]
            .astype("string")
            .str.replace(r"\s+", "", regex=True)
        )

    if "customer_id" in df.columns:
        df = df[df["customer_id"].notna()]

    return df


def clean_discounts(df: pd.DataFrame) -> pd.DataFrame:
    df = common_clean(df)

    # Fix typo from original dataset: Discont → discount
    if "discont" in df.columns:
        df = df.rename(columns={"discont": "discount"})

    df = to_datetime(df, "start")
    df = to_datetime(df, "end")
    df = to_numeric(df, "discount", default=0)

    df = fill_text(df, "category", "all")
    df = fill_text(df, "sub_category", "all")
    df = fill_text(df, "description", "unknown")

    return df


def clean_employees(df: pd.DataFrame) -> pd.DataFrame:
    df = common_clean(df)

    df = to_integer(df, "employee_id")
    df = to_integer(df, "store_id")
    df = lower_text(df, "position")

    if "employee_id" in df.columns:
        df = df[df["employee_id"].notna()]

    if "store_id" in df.columns:
        df = df[df["store_id"].notna()]

    return df


def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    df = common_clean(df)

    df = to_integer(df, "product_id")
    df = to_numeric(df, "production_cost", default=0)

    df = lower_text(df, "category")
    df = lower_text(df, "sub_category")

    # Do not drop color even though many values are missing.
    # It may still be useful later for fashion analysis.
    df = fill_text(df, "color", "unknown")
    df = fill_text(df, "sizes", "unknown")

    description_columns = [
        "description_pt",
        "description_de",
        "description_fr",
        "description_es",
        "description_en",
        "description_zh",
    ]

    for col in description_columns:
        df = fill_text(df, col, "unknown")

    if "product_id" in df.columns:
        df = df[df["product_id"].notna()]

    return df


def clean_stores(df: pd.DataFrame) -> pd.DataFrame:
    df = common_clean(df)

    df = to_integer(df, "store_id")
    df = to_integer(df, "number_of_employees")
    df = to_numeric(df, "latitude")
    df = to_numeric(df, "longitude")

    df = lower_text(df, "country")
    df = lower_text(df, "city")
    df = fill_text(df, "store_name", "unknown")

    # ZIP Code must stay text because some countries use leading zeros or letters.
    if "zip_code" in df.columns:
        df["zip_code"] = df["zip_code"].astype("string").str.strip()

    if "store_id" in df.columns:
        df = df[df["store_id"].notna()]

    return df


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    df = common_clean(df)

    integer_columns = [
        "line",
        "customer_id",
        "product_id",
        "store_id",
        "employee_id",
    ]

    numeric_columns = [
        "unit_price",
        "quantity",
        "discount",
        "line_total",
        "invoice_total",
    ]

    for col in integer_columns:
        df = to_integer(df, col)

    for col in numeric_columns:
        df = to_numeric(df, col, default=0)

    df = to_datetime(df, "date")

    df = fill_text(df, "invoice_id", "unknown")
    df = fill_text(df, "size", "unknown")
    df = fill_text(df, "color", "unknown")
    df = lower_text(df, "currency")
    df = lower_text(df, "currency_symbol")
    df = lower_text(df, "sku")
    df = lower_text(df, "transaction_type")
    df = lower_text(df, "payment_method")

    required_columns = [
        "invoice_id",
        "customer_id",
        "product_id",
        "store_id",
        "date",
    ]

    for col in required_columns:
        if col in df.columns:
            df = df[df[col].notna()]

    # Remove impossible rows
    if "quantity" in df.columns:
        df = df[df["quantity"] > 0]

    if "unit_price" in df.columns:
        df = df[df["unit_price"] >= 0]

    if "line_total" in df.columns:
        df = df[df["line_total"] >= 0]

    # Add time features for dashboard and forecasting
    if "date" in df.columns:
        df["year"] = df["date"].dt.year.astype("Int64")
        df["month"] = df["date"].dt.month.astype("Int64")
        df["day"] = df["date"].dt.day.astype("Int64")
        df["weekday"] = df["date"].dt.dayofweek.astype("Int64")
        df["hour"] = df["date"].dt.hour.astype("Int64")

    return df


CLEANER_MAP: Dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "customers.csv": clean_customers,
    "discounts.csv": clean_discounts,
    "employees.csv": clean_employees,
    "products.csv": clean_products,
    "stores.csv": clean_stores,
    "transactions.csv": clean_transactions,
}


# =========================================================
# REPORT HELPERS
# =========================================================

def missing_report(df: pd.DataFrame) -> dict:
    return {
        col: int(df[col].isna().sum())
        for col in df.columns
    }


def build_file_report(
    file_name: str,
    before_rows: int,
    after_rows: int,
    before_columns: list,
    after_columns: list,
    missing_before: dict,
    missing_after: dict,
    output_path: Path,
    mode: str,
) -> dict:
    return {
        "file": file_name,
        "status": "success",
        "mode": mode,
        "before_rows": int(before_rows),
        "after_rows": int(after_rows),
        "removed_rows": int(before_rows - after_rows),
        "before_columns": before_columns,
        "after_columns": after_columns,
        "missing_values_before": missing_before,
        "missing_values_after": missing_after,
        "output": str(output_path),
    }


def clear_output_folders() -> None:
    for folder in [PROCESSED_DIR, REPORTS_DIR]:
        folder.mkdir(parents=True, exist_ok=True)

        for item in folder.iterdir():
            if item.is_file():
                item.unlink()
            elif item.is_dir():
                shutil.rmtree(item)


# =========================================================
# NORMAL CSV CLEANING
# =========================================================

def clean_normal_file(file_path: Path) -> dict:
    file_name = file_path.name
    cleaner = CLEANER_MAP[file_name]

    df_before = pd.read_csv(file_path, low_memory=False)

    before_rows = len(df_before)
    before_columns = list(df_before.columns)
    missing_before = missing_report(df_before)

    df_after = cleaner(df_before)

    after_rows = len(df_after)
    after_columns = list(df_after.columns)
    missing_after = missing_report(df_after)

    output_path = PROCESSED_DIR / f"{file_path.stem}.parquet"
    df_after.to_parquet(output_path, index=False)

    return build_file_report(
        file_name=file_name,
        before_rows=before_rows,
        after_rows=after_rows,
        before_columns=before_columns,
        after_columns=after_columns,
        missing_before=missing_before,
        missing_after=missing_after,
        output_path=output_path,
        mode="normal",
    )


# =========================================================
# LARGE TRANSACTIONS CLEANING
# =========================================================

def clean_large_transactions_file(
    file_path: Path,
    chunk_size: int = 300_000,
) -> dict:
    output_path = PROCESSED_DIR / "transactions.parquet"

    total_before_rows = 0
    total_after_rows = 0
    chunk_count = 0

    before_columns = None
    after_columns = None

    missing_before_total = {}
    missing_after_total = {}

    seen_hashes = set()
    writer = None

    for chunk in pd.read_csv(file_path, chunksize=chunk_size, low_memory=False):
        chunk_count += 1

        if before_columns is None:
            before_columns = list(chunk.columns)
            missing_before_total = {col: 0 for col in chunk.columns}

        total_before_rows += len(chunk)

        for col in chunk.columns:
            missing_before_total[col] += int(chunk[col].isna().sum())

        cleaned_chunk = clean_transactions(chunk)

        # Remove duplicate rows globally across chunks
        row_hashes = pd.util.hash_pandas_object(cleaned_chunk, index=False)
        keep_mask = ~row_hashes.isin(seen_hashes)

        new_hashes = row_hashes[keep_mask]
        seen_hashes.update(new_hashes.astype("uint64").tolist())

        cleaned_chunk = cleaned_chunk.loc[keep_mask].copy()

        if after_columns is None:
            after_columns = list(cleaned_chunk.columns)
            missing_after_total = {col: 0 for col in cleaned_chunk.columns}

        for col in cleaned_chunk.columns:
            missing_after_total[col] += int(cleaned_chunk[col].isna().sum())

        total_after_rows += len(cleaned_chunk)

        table = pa.Table.from_pandas(cleaned_chunk, preserve_index=False)

        if writer is None:
            writer = pq.ParquetWriter(
                output_path,
                table.schema,
                compression="snappy",
            )

        writer.write_table(table)

        print(
            f"Processed chunk {chunk_count}: "
            f"before={len(chunk)}, after={len(cleaned_chunk)}"
        )

    if writer is not None:
        writer.close()

    return build_file_report(
        file_name=file_path.name,
        before_rows=total_before_rows,
        after_rows=total_after_rows,
        before_columns=before_columns or [],
        after_columns=after_columns or [],
        missing_before=missing_before_total,
        missing_after=missing_after_total,
        output_path=output_path,
        mode="chunked_large_file",
    )


# =========================================================
# MAIN PIPELINE
# =========================================================

def run_cleaning_pipeline(clear_outputs: bool = True) -> dict:
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Raw data folder not found: {RAW_DIR}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    if clear_outputs:
        clear_output_folders()

    final_report = {
        "status": "success",
        "raw_dir": str(RAW_DIR),
        "processed_dir": str(PROCESSED_DIR),
        "reports_dir": str(REPORTS_DIR),
        "files": {},
    }

    for file_name in CLEANER_MAP.keys():
        file_path = RAW_DIR / file_name

        if not file_path.exists():
            final_report["files"][file_name] = {
                "file": file_name,
                "status": "missing",
                "path": str(file_path),
            }
            continue

        print(f"\nCleaning {file_name}...")

        if file_name == "transactions.csv":
            report = clean_large_transactions_file(file_path)
        else:
            report = clean_normal_file(file_path)

        final_report["files"][file_name] = report

    report_path = REPORTS_DIR / "cleaning_report.json"

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(final_report, f, indent=2, ensure_ascii=False)

    final_report["report_path"] = str(report_path)

    return final_report


# =========================================================
# CLI ENTRY POINT
# =========================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean raw CSV files and export Parquet files.")

    parser.add_argument(
        "--no-clear",
        action="store_true",
        help="Do not clear old files in data/processed and reports before running.",
    )

    args = parser.parse_args()

    result = run_cleaning_pipeline(clear_outputs=not args.no_clear)

    print("\nCleaning finished.")
    print(f"Processed data saved to: {PROCESSED_DIR}")
    print(f"Cleaning report saved to: {result['report_path']}")