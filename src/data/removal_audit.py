from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from src.data.clean import (
    ROOT_DIR,
    add_transaction_time_features,
    apply_transaction_text_normalization,
    apply_transaction_type_conversions,
    clean_text_columns,
    standardize_columns,
)

LOGGER = logging.getLogger(__name__)

REMOVAL_REASONS = [
    "duplicate_within_file",
    "duplicate_across_chunks",
    "missing_invoice_id",
    "missing_customer_id",
    "missing_product_id",
    "missing_store_id",
    "invalid_date",
    "quantity_zero_or_negative",
    "unit_price_negative",
    "line_total_negative",
]


def _reason_columns() -> list[str]:
    return [f"reason_{reason}" for reason in REMOVAL_REASONS]


def _audit_metadata_columns() -> set[str]:
    return {"source_row_number", "reason_count_pre_global_dedup", "has_pre_global_removal_reason", "reason_count", "reason_multiple_reasons", "reason_labels"}


def _content_columns(df: pd.DataFrame) -> list[str]:
    excluded = _audit_metadata_columns().union(_reason_columns())
    return [column for column in df.columns if column not in excluded]


def prepare_transaction_chunk(chunk: pd.DataFrame, row_number_start: int) -> pd.DataFrame:
    prepared = standardize_columns(chunk)
    prepared = clean_text_columns(prepared)
    prepared = prepared.reset_index(drop=True)
    prepared["source_row_number"] = pd.RangeIndex(start=row_number_start, stop=row_number_start + len(prepared))
    return prepared


def classify_transaction_chunk_for_removal(prepared_chunk: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    audit = prepared_chunk.copy()
    audit["reason_duplicate_within_file"] = audit.duplicated(subset=_content_columns(audit), keep="first")
    audit["reason_duplicate_across_chunks"] = False

    typed = apply_transaction_type_conversions(audit.copy())
    audit["reason_missing_invoice_id"] = audit["invoice_id"].isna() if "invoice_id" in audit.columns else False
    audit["reason_missing_customer_id"] = typed["customer_id"].isna() if "customer_id" in typed.columns else False
    audit["reason_missing_product_id"] = typed["product_id"].isna() if "product_id" in typed.columns else False
    audit["reason_missing_store_id"] = typed["store_id"].isna() if "store_id" in typed.columns else False
    audit["reason_invalid_date"] = typed["date"].isna() if "date" in typed.columns else False
    audit["reason_quantity_zero_or_negative"] = (
        typed["quantity"].fillna(0) <= 0 if "quantity" in typed.columns else False
    )
    audit["reason_unit_price_negative"] = (
        typed["unit_price"].fillna(0) < 0 if "unit_price" in typed.columns else False
    )
    audit["reason_line_total_negative"] = (
        typed["line_total"].fillna(0) < 0 if "line_total" in typed.columns else False
    )

    reason_cols = _reason_columns()
    audit["reason_count_pre_global_dedup"] = audit[reason_cols].sum(axis=1)
    audit["has_pre_global_removal_reason"] = audit["reason_count_pre_global_dedup"] > 0

    filtered = audit.loc[~audit["has_pre_global_removal_reason"]].copy()
    filtered = apply_transaction_type_conversions(filtered)
    filtered = apply_transaction_text_normalization(filtered)
    filtered = add_transaction_time_features(filtered)
    return audit, filtered


def classify_duplicate_across_chunks(
    cleaned_chunk: pd.DataFrame,
    seen_hashes: set[int],
) -> tuple[pd.Series, set[int]]:
    if cleaned_chunk.empty:
        duplicate_mask = pd.Series([], dtype="bool", index=cleaned_chunk.index)
        return duplicate_mask, seen_hashes
    row_hashes = pd.util.hash_pandas_object(cleaned_chunk[_content_columns(cleaned_chunk)], index=False)
    duplicate_mask = row_hashes.isin(seen_hashes)
    seen_hashes.update(row_hashes.loc[~duplicate_mask].astype("uint64").tolist())
    return duplicate_mask, seen_hashes


def enrich_removed_rows_for_output(removed_rows: pd.DataFrame) -> pd.DataFrame:
    output = removed_rows.copy()
    reason_cols = _reason_columns()
    output["reason_count"] = output[reason_cols].sum(axis=1)
    output["reason_multiple_reasons"] = output["reason_count"] > 1
    output["reason_labels"] = output.apply(
        lambda row: "|".join(
            reason.replace("reason_", "")
            for reason in reason_cols
            if bool(row[reason])
        ),
        axis=1,
    )
    return output


def summarize_removed_rows(
    removed_rows: pd.DataFrame,
    raw_row_count: int,
    processed_row_count: int,
    expected_processed_row_count: int | None,
) -> dict[str, Any]:
    reason_counts = {
        reason: int(removed_rows[f"reason_{reason}"].sum()) for reason in REMOVAL_REASONS
    }
    total_removed_rows = int(len(removed_rows))
    multiple_reasons_count = int((removed_rows["reason_count"] > 1).sum()) if not removed_rows.empty else 0
    invalid_numeric_counts = {
        "quantity_parse_failed": int(
            pd.to_numeric(removed_rows.get("quantity"), errors="coerce").isna().sum()
        )
        if "quantity" in removed_rows.columns
        else 0,
        "unit_price_parse_failed": int(
            pd.to_numeric(removed_rows.get("unit_price"), errors="coerce").isna().sum()
        )
        if "unit_price" in removed_rows.columns
        else 0,
        "line_total_parse_failed": int(
            pd.to_numeric(removed_rows.get("line_total"), errors="coerce").isna().sum()
        )
        if "line_total" in removed_rows.columns
        else 0,
    }
    invalid_date_count = int(pd.to_datetime(removed_rows.get("date"), errors="coerce").isna().sum()) if "date" in removed_rows.columns else 0

    recommendation = "investigate_further"
    if expected_processed_row_count is not None and total_removed_rows == raw_row_count - expected_processed_row_count:
        recommendation = "regenerate_to_processed_v2"
    if expected_processed_row_count is not None and processed_row_count != expected_processed_row_count:
        recommendation = "investigate_further"

    return {
        "raw_transaction_row_count": raw_row_count,
        "current_processed_transaction_row_count": processed_row_count,
        "expected_processed_transaction_row_count": expected_processed_row_count,
        "total_removed_rows": total_removed_rows,
        "removed_rows_by_reason": reason_counts,
        "rows_with_multiple_reasons": multiple_reasons_count,
        "duplicate_counts": {
            "duplicate_within_file": reason_counts["duplicate_within_file"],
            "duplicate_across_chunks": reason_counts["duplicate_across_chunks"],
        },
        "missing_key_counts": {
            "missing_invoice_id": reason_counts["missing_invoice_id"],
            "missing_customer_id": reason_counts["missing_customer_id"],
            "missing_product_id": reason_counts["missing_product_id"],
            "missing_store_id": reason_counts["missing_store_id"],
        },
        "invalid_counts": {
            "invalid_date": reason_counts["invalid_date"],
            "invalid_date_rows_in_removed_sample": invalid_date_count,
            **invalid_numeric_counts,
            "quantity_zero_or_negative": reason_counts["quantity_zero_or_negative"],
            "unit_price_negative": reason_counts["unit_price_negative"],
            "line_total_negative": reason_counts["line_total_negative"],
        },
        "explains_current_processed_row_count": processed_row_count == raw_row_count - total_removed_rows,
        "recommendation": recommendation,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Transactions Removed Rows Audit",
        "",
        f"- Raw transaction row count: {summary['raw_transaction_row_count']}",
        f"- Current processed transaction row count: {summary['current_processed_transaction_row_count']}",
        f"- Expected processed transaction row count: {summary['expected_processed_transaction_row_count']}",
        f"- Total removed rows: {summary['total_removed_rows']}",
        f"- Rows with multiple reasons: {summary['rows_with_multiple_reasons']}",
        f"- Explains current processed row count: {summary['explains_current_processed_row_count']}",
        f"- Recommendation: `{summary['recommendation']}`",
        "",
        "## Removed Rows By Reason",
        "",
    ]
    for reason, count in summary["removed_rows_by_reason"].items():
        lines.append(f"- {reason}: {count}")
    lines.extend(
        [
            "",
            "## Key Counts",
            "",
            f"- duplicate_within_file: {summary['duplicate_counts']['duplicate_within_file']}",
            f"- duplicate_across_chunks: {summary['duplicate_counts']['duplicate_across_chunks']}",
            f"- missing_invoice_id: {summary['missing_key_counts']['missing_invoice_id']}",
            f"- missing_customer_id: {summary['missing_key_counts']['missing_customer_id']}",
            f"- missing_product_id: {summary['missing_key_counts']['missing_product_id']}",
            f"- missing_store_id: {summary['missing_key_counts']['missing_store_id']}",
            "",
            "## Invalid Counts",
            "",
        ]
    )
    for metric, count in summary["invalid_counts"].items():
        lines.append(f"- {metric}: {count}")
    lines.extend(
        [
            "",
            "## Sample Output",
            "",
            f"- Sample file: `{report['sample_output_path']}`",
            f"- Sample rows written: {report['sample_row_count']}",
            "",
        ]
    )
    return "\n".join(lines)


def write_audit_outputs(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "transactions_removed_rows_audit.json"
    markdown_path = output_dir / "transactions_removed_rows_audit.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    markdown_path.write_text(render_markdown_report(report), encoding="utf-8")
    return json_path, markdown_path


def run_transactions_removal_audit(
    root_dir: Path = ROOT_DIR,
    chunk_size: int = 300_000,
    sample_limit: int = 1_000,
) -> dict[str, Any]:
    raw_path = root_dir / "data" / "raw" / "transactions.csv"
    processed_path = root_dir / "data" / "processed" / "transactions.parquet"
    reports_dir = root_dir / "reports" / "tables"
    reports_dir.mkdir(parents=True, exist_ok=True)

    current_processed_row_count = len(pd.read_parquet(processed_path, columns=["invoice_id"]))
    raw_row_count = 0
    seen_hashes: set[int] = set()
    removed_parts: list[pd.DataFrame] = []
    sample_parts: list[pd.DataFrame] = []
    row_number_start = 1

    for chunk_index, chunk in enumerate(
        pd.read_csv(raw_path, chunksize=chunk_size, low_memory=False),
        start=1,
    ):
        prepared = prepare_transaction_chunk(chunk, row_number_start=row_number_start)
        raw_row_count += len(prepared)
        row_number_start += len(prepared)

        audited_chunk, cleaned_chunk = classify_transaction_chunk_for_removal(prepared)
        candidate_rows = audited_chunk.loc[~audited_chunk["has_pre_global_removal_reason"]].copy()
        duplicate_across_chunks_mask, seen_hashes = classify_duplicate_across_chunks(cleaned_chunk, seen_hashes)
        candidate_rows["reason_duplicate_across_chunks"] = duplicate_across_chunks_mask.to_numpy()
        removed_chunk = pd.concat(
            [
                audited_chunk.loc[audited_chunk["has_pre_global_removal_reason"]].copy(),
                candidate_rows.loc[candidate_rows["reason_duplicate_across_chunks"]].copy(),
            ],
            ignore_index=True,
        )

        for reason_column in _reason_columns():
            if reason_column not in removed_chunk.columns:
                removed_chunk[reason_column] = False
        removed_chunk = enrich_removed_rows_for_output(removed_chunk)
        removed_parts.append(removed_chunk)

        if sample_limit > 0 and sum(len(part) for part in sample_parts) < sample_limit:
            remaining = sample_limit - sum(len(part) for part in sample_parts)
            sample_parts.append(removed_chunk.head(remaining))

        LOGGER.info(
            "Audited transaction chunk %s: raw=%s removed=%s kept=%s",
            chunk_index,
            len(prepared),
            len(removed_chunk),
            len(prepared) - len(removed_chunk),
        )

    removed_rows = pd.concat(removed_parts, ignore_index=True) if removed_parts else pd.DataFrame()
    removed_rows = enrich_removed_rows_for_output(removed_rows) if not removed_rows.empty else removed_rows

    sample_rows = pd.concat(sample_parts, ignore_index=True) if sample_parts else pd.DataFrame()
    sample_output_path = reports_dir / "transactions_removed_rows_sample.csv"
    if not sample_rows.empty:
        sample_rows.to_csv(sample_output_path, index=False)
    else:
        pd.DataFrame().to_csv(sample_output_path, index=False)

    expected_processed_row_count = raw_row_count - len(removed_rows)
    summary = summarize_removed_rows(
        removed_rows=removed_rows,
        raw_row_count=raw_row_count,
        processed_row_count=current_processed_row_count,
        expected_processed_row_count=expected_processed_row_count,
    )

    report = {
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "summary": summary,
        "sample_output_path": str(sample_output_path),
        "sample_row_count": int(len(sample_rows)),
    }
    report["removed_rows_example_counts"] = {
        "first_sample_reason_labels": sample_rows["reason_labels"].head(10).tolist() if not sample_rows.empty else []
    }
    write_audit_outputs(report, reports_dir)
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    report = run_transactions_removal_audit()
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
