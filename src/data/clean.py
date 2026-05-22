from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Callable

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

LOGGER = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT_DIR / "data" / "raw"
DEFAULT_PROCESSED_OUTPUT_DIR = ROOT_DIR / "data" / "_tmp_processed_candidate"
REPORTS_DIR = ROOT_DIR / "reports"


def standardize_column_name(column_name: str) -> str:
    column_name = str(column_name).strip().lower()
    column_name = re.sub(r"[^a-z0-9]+", "_", column_name)
    column_name = re.sub(r"_+", "_", column_name)
    return column_name.strip("_")


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    standardized = df.copy()
    standardized.columns = [standardize_column_name(column) for column in standardized.columns]
    return standardized


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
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
    for column in cleaned.select_dtypes(include=["object", "string"]).columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        cleaned[column] = cleaned[column].replace(missing_like_values)
    return cleaned


def drop_exact_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates()


def common_clean(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = standardize_columns(df)
    cleaned = clean_text_columns(cleaned)
    cleaned = drop_exact_duplicates(cleaned)
    return cleaned


def to_datetime(df: pd.DataFrame, column: str) -> pd.DataFrame:
    converted = df.copy()
    if column in converted.columns:
        converted[column] = pd.to_datetime(converted[column], errors="coerce")
    return converted


def to_numeric(df: pd.DataFrame, column: str, default: float | int | None = None) -> pd.DataFrame:
    converted = df.copy()
    if column in converted.columns:
        converted[column] = pd.to_numeric(converted[column], errors="coerce")
        if default is not None:
            converted[column] = converted[column].fillna(default)
    return converted


def to_integer(df: pd.DataFrame, column: str) -> pd.DataFrame:
    converted = df.copy()
    if column in converted.columns:
        converted[column] = pd.to_numeric(converted[column], errors="coerce").astype("Int64")
    return converted


def fill_text(df: pd.DataFrame, column: str, value: str = "unknown") -> pd.DataFrame:
    filled = df.copy()
    if column in filled.columns:
        filled[column] = filled[column].fillna(value).astype("string").str.lower().str.strip()
    return filled


def lower_text(df: pd.DataFrame, column: str) -> pd.DataFrame:
    lowered = df.copy()
    if column in lowered.columns:
        lowered[column] = lowered[column].astype("string").str.lower().str.strip()
    return lowered


def add_transaction_time_features(df: pd.DataFrame) -> pd.DataFrame:
    enriched = df.copy()
    if "date" in enriched.columns:
        enriched["year"] = enriched["date"].dt.year.astype("Int64")
        enriched["month"] = enriched["date"].dt.month.astype("Int64")
        enriched["day"] = enriched["date"].dt.day.astype("Int64")
        enriched["weekday"] = enriched["date"].dt.dayofweek.astype("Int64")
        enriched["hour"] = enriched["date"].dt.hour.astype("Int64")
    return enriched


def apply_transaction_type_conversions(df: pd.DataFrame) -> pd.DataFrame:
    converted = df.copy()
    integer_columns = ["line", "customer_id", "product_id", "store_id", "employee_id"]
    numeric_columns = ["unit_price", "quantity", "discount", "line_total", "invoice_total"]
    for column in integer_columns:
        converted = to_integer(converted, column)
    for column in numeric_columns:
        converted = to_numeric(converted, column, default=0)
    converted = to_datetime(converted, "date")
    return converted


def apply_transaction_text_normalization(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()
    normalized = fill_text(normalized, "invoice_id", "unknown")
    normalized = fill_text(normalized, "size", "unknown")
    normalized = fill_text(normalized, "color", "unknown")
    normalized = lower_text(normalized, "currency")
    normalized = lower_text(normalized, "currency_symbol")
    normalized = lower_text(normalized, "sku")
    normalized = lower_text(normalized, "transaction_type")
    normalized = lower_text(normalized, "payment_method")
    return normalized


def filter_clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    filtered = df.copy()
    required_columns = ["invoice_id", "customer_id", "product_id", "store_id", "date"]
    for column in required_columns:
        if column in filtered.columns:
            filtered = filtered[filtered[column].notna()]
    if "quantity" in filtered.columns:
        filtered = filtered[filtered["quantity"] > 0]
    if "unit_price" in filtered.columns:
        filtered = filtered[filtered["unit_price"] >= 0]
    if "line_total" in filtered.columns:
        filtered = filtered[filtered["line_total"] >= 0]
    return filtered


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = common_clean(df)
    cleaned = to_integer(cleaned, "customer_id")
    cleaned = to_datetime(cleaned, "date_of_birth")
    cleaned = lower_text(cleaned, "email")
    cleaned = lower_text(cleaned, "gender")
    cleaned = fill_text(cleaned, "job_title", "unknown")
    if "telephone" in cleaned.columns:
        cleaned["telephone"] = cleaned["telephone"].astype("string").str.replace(r"\s+", "", regex=True)
    if "customer_id" in cleaned.columns:
        cleaned = cleaned[cleaned["customer_id"].notna()]
    return cleaned


def clean_discounts(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = common_clean(df)
    if "discont" in cleaned.columns:
        cleaned = cleaned.rename(columns={"discont": "discount"})
    cleaned = to_datetime(cleaned, "start")
    cleaned = to_datetime(cleaned, "end")
    cleaned = to_numeric(cleaned, "discount", default=0)
    cleaned = fill_text(cleaned, "category", "all")
    cleaned = fill_text(cleaned, "sub_category", "all")
    cleaned = fill_text(cleaned, "description", "unknown")
    return cleaned


def clean_employees(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = common_clean(df)
    cleaned = to_integer(cleaned, "employee_id")
    cleaned = to_integer(cleaned, "store_id")
    cleaned = lower_text(cleaned, "position")
    if "employee_id" in cleaned.columns:
        cleaned = cleaned[cleaned["employee_id"].notna()]
    if "store_id" in cleaned.columns:
        cleaned = cleaned[cleaned["store_id"].notna()]
    return cleaned


def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = common_clean(df)
    cleaned = to_integer(cleaned, "product_id")
    cleaned = to_numeric(cleaned, "production_cost", default=0)
    cleaned = lower_text(cleaned, "category")
    cleaned = lower_text(cleaned, "sub_category")
    cleaned = fill_text(cleaned, "color", "unknown")
    cleaned = fill_text(cleaned, "sizes", "unknown")
    for column in [
        "description_pt",
        "description_de",
        "description_fr",
        "description_es",
        "description_en",
        "description_zh",
    ]:
        cleaned = fill_text(cleaned, column, "unknown")
    if "product_id" in cleaned.columns:
        cleaned = cleaned[cleaned["product_id"].notna()]
    return cleaned


def clean_stores(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = common_clean(df)
    cleaned = to_integer(cleaned, "store_id")
    cleaned = to_integer(cleaned, "number_of_employees")
    cleaned = to_numeric(cleaned, "latitude")
    cleaned = to_numeric(cleaned, "longitude")
    cleaned = lower_text(cleaned, "country")
    cleaned = lower_text(cleaned, "city")
    cleaned = fill_text(cleaned, "store_name", "unknown")
    if "zip_code" in cleaned.columns:
        cleaned["zip_code"] = cleaned["zip_code"].astype("string").str.strip()
    if "store_id" in cleaned.columns:
        cleaned = cleaned[cleaned["store_id"].notna()]
    return cleaned


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = common_clean(df)
    cleaned = apply_transaction_type_conversions(cleaned)
    cleaned = apply_transaction_text_normalization(cleaned)
    cleaned = filter_clean_transactions(cleaned)
    cleaned = add_transaction_time_features(cleaned)
    return cleaned


CLEANER_MAP: dict[str, Callable[[pd.DataFrame], pd.DataFrame]] = {
    "customers.csv": clean_customers,
    "discounts.csv": clean_discounts,
    "employees.csv": clean_employees,
    "products.csv": clean_products,
    "stores.csv": clean_stores,
    "transactions.csv": clean_transactions,
}


def missing_report(df: pd.DataFrame) -> dict[str, int]:
    return {column: int(df[column].isna().sum()) for column in df.columns}


def build_file_report(
    file_name: str,
    before_rows: int,
    after_rows: int,
    before_columns: list[str],
    after_columns: list[str],
    missing_before: dict[str, int],
    missing_after: dict[str, int],
    output_path: Path,
    mode: str,
) -> dict[str, object]:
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


def _ensure_output_path(output_path: Path, overwrite: bool) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing file: {output_path}")


def clean_normal_file(
    file_path: Path,
    output_dir: Path,
    overwrite: bool = False,
) -> dict[str, object]:
    cleaner = CLEANER_MAP[file_path.name]
    raw_df = pd.read_csv(file_path, low_memory=False)
    cleaned_df = cleaner(raw_df)
    output_path = output_dir / f"{file_path.stem}.parquet"
    _ensure_output_path(output_path, overwrite=overwrite)
    cleaned_df.to_parquet(output_path, index=False)
    return build_file_report(
        file_name=file_path.name,
        before_rows=len(raw_df),
        after_rows=len(cleaned_df),
        before_columns=list(raw_df.columns),
        after_columns=list(cleaned_df.columns),
        missing_before=missing_report(raw_df),
        missing_after=missing_report(cleaned_df),
        output_path=output_path,
        mode="normal",
    )


def clean_large_transactions_file(
    file_path: Path,
    output_dir: Path,
    overwrite: bool = False,
    chunk_size: int = 300_000,
) -> dict[str, object]:
    output_path = output_dir / "transactions.parquet"
    _ensure_output_path(output_path, overwrite=overwrite)

    total_before_rows = 0
    total_after_rows = 0
    before_columns: list[str] | None = None
    after_columns: list[str] | None = None
    missing_before_total: dict[str, int] = {}
    missing_after_total: dict[str, int] = {}
    seen_hashes: set[int] = set()
    writer: pq.ParquetWriter | None = None

    try:
        for chunk_index, chunk in enumerate(
            pd.read_csv(file_path, chunksize=chunk_size, low_memory=False),
            start=1,
        ):
            total_before_rows += len(chunk)
            if before_columns is None:
                before_columns = list(chunk.columns)
                missing_before_total = {column: 0 for column in before_columns}
            for column in chunk.columns:
                missing_before_total[column] += int(chunk[column].isna().sum())

            cleaned_chunk = clean_transactions(chunk)
            row_hashes = pd.util.hash_pandas_object(cleaned_chunk, index=False)
            keep_mask = ~row_hashes.isin(seen_hashes)
            seen_hashes.update(row_hashes.loc[keep_mask].astype("uint64").tolist())
            cleaned_chunk = cleaned_chunk.loc[keep_mask].copy()

            if after_columns is None:
                after_columns = list(cleaned_chunk.columns)
                missing_after_total = {column: 0 for column in after_columns}
            for column in cleaned_chunk.columns:
                missing_after_total[column] += int(cleaned_chunk[column].isna().sum())

            total_after_rows += len(cleaned_chunk)
            table = pa.Table.from_pandas(cleaned_chunk, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(output_path, table.schema, compression="snappy")
            writer.write_table(table)
            LOGGER.info(
                "Processed transaction chunk %s: before=%s after=%s",
                chunk_index,
                len(chunk),
                len(cleaned_chunk),
            )
    except Exception:
        if writer is not None:
            writer.close()
        if output_path.exists():
            output_path.unlink()
        raise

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


def run_cleaning_pipeline(
    raw_dir: Path = RAW_DIR,
    processed_output_dir: Path = DEFAULT_PROCESSED_OUTPUT_DIR,
    report_path: Path | None = None,
    overwrite: bool = False,
    chunk_size: int = 300_000,
) -> dict[str, object]:
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw data folder not found: {raw_dir}")

    processed_output_dir.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    final_report: dict[str, object] = {
        "status": "success",
        "raw_dir": str(raw_dir),
        "processed_dir": str(processed_output_dir),
        "reports_dir": str(REPORTS_DIR),
        "files": {},
    }

    for file_name in CLEANER_MAP:
        file_path = raw_dir / file_name
        if not file_path.exists():
            final_report["files"][file_name] = {
                "file": file_name,
                "status": "missing",
                "path": str(file_path),
            }
            continue
        if file_name == "transactions.csv":
            report = clean_large_transactions_file(
                file_path,
                output_dir=processed_output_dir,
                overwrite=overwrite,
                chunk_size=chunk_size,
            )
        else:
            report = clean_normal_file(file_path, output_dir=processed_output_dir, overwrite=overwrite)
        final_report["files"][file_name] = report

    resolved_report_path = report_path or REPORTS_DIR / "tables" / "cleaning_report_v2.json"
    resolved_report_path.parent.mkdir(parents=True, exist_ok=True)
    resolved_report_path.write_text(json.dumps(final_report, indent=2), encoding="utf-8")
    final_report["report_path"] = str(resolved_report_path)
    return final_report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    result = run_cleaning_pipeline()
    print(json.dumps({"processed_dir": result["processed_dir"], "report_path": result["report_path"]}, indent=2))


if __name__ == "__main__":
    main()
