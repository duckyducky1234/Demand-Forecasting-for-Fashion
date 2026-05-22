from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import pyarrow.parquet as pq

from src.data.clean import ROOT_DIR, run_cleaning_pipeline
from src.data.schemas import TableContract, load_validation_contracts
from src.data.validate import get_raw_row_count, load_cleaning_report

LOGGER = logging.getLogger(__name__)

TMP_CANDIDATE_DIR = ROOT_DIR / "data" / "_tmp_processed_candidate"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
LEGACY_PROCESSED_V2_DIR = ROOT_DIR / "data" / "processed_v2"
REPORTS_TABLES_DIR = ROOT_DIR / "reports" / "tables"
FLOAT_TOLERANCE = 1e-4


def _read_schema_map(parquet_path: Path) -> dict[str, str]:
    schema = pq.read_schema(parquet_path)
    return {field.name: str(field.type) for field in schema}


def _quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _null_count_query(parquet_path: Path, columns: list[str]) -> dict[str, int]:
    if not columns:
        return {}
    select_clause = ", ".join(
        f"sum(case when {_quote_identifier(column)} is null then 1 else 0 end) as {_quote_identifier(column)}"
        for column in columns
    )
    sql = f"select {select_clause} from read_parquet('{parquet_path.as_posix()}')"
    row = duckdb.sql(sql).fetchone()
    return {column: int(value or 0) for column, value in zip(columns, row, strict=True)}


def _duplicate_key_count(parquet_path: Path, key_columns: list[str]) -> int:
    if not key_columns:
        return 0
    columns_sql = ", ".join(_quote_identifier(column) for column in key_columns)
    sql = f"""
        select coalesce(sum(row_count), 0)
        from (
            select count(*) as row_count
            from read_parquet('{parquet_path.as_posix()}')
            group by {columns_sql}
            having count(*) > 1
        )
    """
    value = duckdb.sql(sql).fetchone()[0]
    return int(value or 0)


def _placeholder_counts(parquet_path: Path, placeholder_checks: dict[str, list[str]]) -> dict[str, dict[str, int]]:
    results: dict[str, dict[str, int]] = {}
    for placeholder, columns in placeholder_checks.items():
        if not columns:
            continue
        select_clause = ", ".join(
            "sum(case when lower(trim(cast("
            f"{_quote_identifier(column)} as varchar))) = '{placeholder.lower()}' then 1 else 0 end) "
            f"as {_quote_identifier(column)}"
            for column in columns
        )
        sql = f"select {select_clause} from read_parquet('{parquet_path.as_posix()}')"
        row = duckdb.sql(sql).fetchone()
        results[placeholder] = {
            column: int(value or 0) for column, value in zip(columns, row, strict=True)
        }
    return results


def _invalid_numeric_counts(parquet_path: Path, columns: list[str]) -> dict[str, int]:
    if not columns:
        return {}
    select_parts = []
    for column in columns:
        quoted = _quote_identifier(column)
        select_parts.append(
            f"sum(case when {quoted} is null then 1 else 0 end) as {_quote_identifier(column)}"
        )
    row = duckdb.sql(
        f"select {', '.join(select_parts)} from read_parquet('{parquet_path.as_posix()}')"
    ).fetchone()
    return {column: int(value or 0) for column, value in zip(columns, row, strict=True)}


def _negative_rule_counts(parquet_path: Path, contract: TableContract) -> dict[str, int]:
    select_parts: list[str] = []
    output_columns: list[str] = []
    for column in contract.positive_columns:
        quoted = _quote_identifier(column)
        output_columns.append(f"{column}_non_positive")
        select_parts.append(
            f"sum(case when {quoted} <= 0 then 1 else 0 end) as {_quote_identifier(f'{column}_non_positive')}"
        )
    for column in contract.non_negative_columns:
        quoted = _quote_identifier(column)
        output_columns.append(f"{column}_negative")
        select_parts.append(
            f"sum(case when {quoted} < 0 then 1 else 0 end) as {_quote_identifier(f'{column}_negative')}"
        )
    if not select_parts:
        return {}
    row = duckdb.sql(
        f"select {', '.join(select_parts)} from read_parquet('{parquet_path.as_posix()}')"
    ).fetchone()
    return {column: int(value or 0) for column, value in zip(output_columns, row, strict=True)}


def _date_null_counts(parquet_path: Path, date_columns: list[str]) -> dict[str, int]:
    return _null_count_query(parquet_path, date_columns)


def _table_row_count(parquet_path: Path) -> int:
    return int(pq.ParquetFile(parquet_path).metadata.num_rows)


def profile_processed_table(parquet_path: Path, contract: TableContract, raw_dir: Path) -> dict[str, Any]:
    schema_map = _read_schema_map(parquet_path)
    row_count = _table_row_count(parquet_path)
    missing_values = _null_count_query(parquet_path, list(schema_map.keys()))
    key_columns = contract.unique_key or contract.duplicate_report_key
    duplicate_count = _duplicate_key_count(parquet_path, key_columns)
    placeholder_counts = _placeholder_counts(parquet_path, contract.placeholder_checks)
    invalid_dates = _date_null_counts(parquet_path, contract.date_columns)
    invalid_numeric = _invalid_numeric_counts(parquet_path, contract.numeric_columns)
    rule_failures = _negative_rule_counts(parquet_path, contract)
    raw_row_count = get_raw_row_count(raw_dir / contract.raw_file)
    return {
        "row_count": row_count,
        "columns": list(schema_map.keys()),
        "dtypes": schema_map,
        "missing_values": missing_values,
        "duplicate_key_rows": duplicate_count,
        "placeholder_counts": placeholder_counts,
        "invalid_dates": invalid_dates,
        "invalid_numeric_values": invalid_numeric,
        "rule_failures": rule_failures,
        "raw_row_count": raw_row_count,
        "raw_to_processed_difference": raw_row_count - row_count,
        "required_columns_missing": [column for column in contract.required_columns if column not in schema_map],
    }


def build_transactions_business_totals(
    transactions_path: Path,
    products_path: Path,
) -> dict[str, Any]:
    totals_sql = f"""
        select
            cast(sum(quantity) as double) as total_quantity,
            cast(sum(line_total) as double) as total_line_total,
            count(distinct invoice_id) as total_transaction_count,
            count(*) as total_rows
        from read_parquet('{transactions_path.as_posix()}')
    """
    total_quantity, total_line_total, total_transaction_count, total_rows = duckdb.sql(totals_sql).fetchone()
    group_sql = f"""
        select
            p.category as category,
            p.sub_category as sub_category,
            cast(sum(t.quantity) as double) as total_quantity,
            cast(sum(t.line_total) as double) as total_line_total,
            count(*) as total_rows
        from read_parquet('{transactions_path.as_posix()}') t
        left join read_parquet('{products_path.as_posix()}') p
        on t.product_id = p.product_id
        group by 1, 2
        order by 1, 2
    """
    grouped = duckdb.sql(group_sql).df()
    return {
        "total_quantity": float(total_quantity or 0.0),
        "total_line_total": float(total_line_total or 0.0),
        "total_transaction_count": int(total_transaction_count or 0),
        "total_rows": int(total_rows or 0),
        "category_subcategory_totals": grouped,
    }


def compare_group_totals(existing: pd.DataFrame, candidate: pd.DataFrame) -> dict[str, Any]:
    merged = existing.merge(
        candidate,
        on=["category", "sub_category"],
        how="outer",
        suffixes=("_existing", "_candidate"),
    ).fillna(0)
    merged["quantity_diff"] = merged["total_quantity_candidate"] - merged["total_quantity_existing"]
    merged["line_total_diff"] = merged["total_line_total_candidate"] - merged["total_line_total_existing"]
    merged["row_diff"] = merged["total_rows_candidate"] - merged["total_rows_existing"]
    changed = merged.loc[
        (merged["quantity_diff"].abs() > FLOAT_TOLERANCE)
        | (merged["line_total_diff"].abs() > FLOAT_TOLERANCE)
        | (merged["row_diff"] != 0)
    ]
    return {
        "changed_group_count": int(len(changed)),
        "max_abs_quantity_diff": float(merged["quantity_diff"].abs().max() if not merged.empty else 0.0),
        "max_abs_line_total_diff": float(merged["line_total_diff"].abs().max() if not merged.empty else 0.0),
        "max_abs_row_diff": int(merged["row_diff"].abs().max() if not merged.empty else 0),
    }


def compare_table_profiles(
    table_name: str,
    existing_profile: dict[str, Any],
    candidate_profile: dict[str, Any],
) -> dict[str, Any]:
    return {
        "table": table_name,
        "row_count_match": existing_profile["row_count"] == candidate_profile["row_count"],
        "column_match": existing_profile["columns"] == candidate_profile["columns"],
        "dtype_match": existing_profile["dtypes"] == candidate_profile["dtypes"],
        "missing_values_match": existing_profile["missing_values"] == candidate_profile["missing_values"],
        "duplicate_key_rows_match": existing_profile["duplicate_key_rows"] == candidate_profile["duplicate_key_rows"],
        "placeholder_counts_match": existing_profile["placeholder_counts"] == candidate_profile["placeholder_counts"],
        "invalid_dates_match": existing_profile["invalid_dates"] == candidate_profile["invalid_dates"],
        "invalid_numeric_values_match": existing_profile["invalid_numeric_values"] == candidate_profile["invalid_numeric_values"],
        "rule_failures_match": existing_profile["rule_failures"] == candidate_profile["rule_failures"],
        "existing": existing_profile,
        "candidate": candidate_profile,
    }


def compare_business_totals(existing: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "total_quantity_match": abs(existing["total_quantity"] - candidate["total_quantity"]) <= FLOAT_TOLERANCE,
        "total_line_total_match": abs(existing["total_line_total"] - candidate["total_line_total"]) <= FLOAT_TOLERANCE,
        "total_transaction_count_match": existing["total_transaction_count"] == candidate["total_transaction_count"],
        "total_rows_match": existing["total_rows"] == candidate["total_rows"],
        "category_subcategory_comparison": compare_group_totals(
            existing["category_subcategory_totals"],
            candidate["category_subcategory_totals"],
        ),
        "existing": {
            key: value for key, value in existing.items() if key != "category_subcategory_totals"
        },
        "candidate": {
            key: value for key, value in candidate.items() if key != "category_subcategory_totals"
        },
    }


def build_negative_line_total_summary(raw_transactions_path: Path, output_dir: Path) -> tuple[Path, Path, dict[str, Any]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_csv_path = output_dir / "negative_line_total_summary.csv"
    markdown_path = output_dir / "negative_line_total_business_audit.md"
    summary_sql = f"""
        with negative_rows as (
            select
                coalesce(lower(trim("Transaction Type")), 'unknown') as transaction_type,
                coalesce(lower(trim("Payment Method")), 'unknown') as payment_method,
                coalesce(lower(trim("Currency")), 'unknown') as currency,
                cast(date_trunc('month', cast("Date" as timestamp)) as date) as month_start,
                count(*) as row_count,
                cast(sum(cast("Quantity" as double)) as double) as total_quantity,
                cast(sum(cast("Line Total" as double)) as double) as total_line_total
            from read_csv_auto('{raw_transactions_path.as_posix()}', header=true)
            where cast("Line Total" as double) < 0
            group by 1, 2, 3, 4
            order by month_start, transaction_type, payment_method
        )
        select * from negative_rows
    """
    summary_df = duckdb.sql(summary_sql).df()
    summary_df.to_csv(summary_csv_path, index=False)

    overview_sql = f"""
        select
            count(*) as row_count,
            cast(sum(cast("Quantity" as double)) as double) as total_quantity,
            cast(sum(cast("Line Total" as double)) as double) as total_line_total
        from read_csv_auto('{raw_transactions_path.as_posix()}', header=true)
        where cast("Line Total" as double) < 0
    """
    row_count, total_quantity, total_line_total = duckdb.sql(overview_sql).fetchone()
    markdown = "\n".join(
        [
            "# Negative Line Total Business Audit",
            "",
            "- Interpretation: negative `line_total` rows are treated as negative-revenue transactions such as returns, refunds, or corrections unless future business rules refine this.",
            f"- Raw negative-line-total row count: {int(row_count or 0)}",
            f"- Raw negative-line-total total quantity: {float(total_quantity or 0.0)}",
            f"- Raw negative-line-total total line_total: {float(total_line_total or 0.0)}",
            "- Forecasting-ready `data/processed/transactions.parquet` excludes these rows to preserve the audited cleaning behavior.",
            f"- Summary CSV: `{summary_csv_path}`",
            "",
        ]
    )
    markdown_path.write_text(markdown, encoding="utf-8")
    return summary_csv_path, markdown_path, {
        "row_count": int(row_count or 0),
        "total_quantity": float(total_quantity or 0.0),
        "total_line_total": float(total_line_total or 0.0),
    }


def decide_final_selection(comparison_report: dict[str, Any]) -> str:
    candidate_passes = comparison_report["candidate_validation_passed"]
    explains_removals = comparison_report["candidate_matches_m3_removal_audit"]
    expected_txn_rows = comparison_report["candidate_transaction_row_count_matches_expected"]
    no_new_issues = comparison_report["candidate_has_no_new_issues"]
    totals_match = comparison_report["business_totals_match"]
    schema_compatible = comparison_report["schema_compatible"]
    safer_cleaner = comparison_report["candidate_generated_by_safer_cleaner"]

    if candidate_passes and explains_removals and expected_txn_rows and no_new_issues and totals_match and schema_compatible and safer_cleaner:
        return "replace_with_candidate"
    if totals_match and schema_compatible and not no_new_issues:
        return "keep_existing_processed"
    return "investigate_further"


def safe_remove_directory(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)


def apply_selection_decision(
    decision: str,
    processed_dir: Path,
    candidate_dir: Path,
    legacy_processed_v2_dir: Path,
) -> dict[str, Any]:
    actions: list[str] = []
    if decision == "replace_with_candidate":
        if not candidate_dir.exists():
            raise FileNotFoundError(f"Candidate directory missing: {candidate_dir}")
        backup_dir = processed_dir.parent / "_backup_processed_previous"
        safe_remove_directory(backup_dir)
        processed_dir.rename(backup_dir)
        try:
            candidate_dir.rename(processed_dir)
        except Exception:
            if not processed_dir.exists() and backup_dir.exists():
                backup_dir.rename(processed_dir)
            raise
        safe_remove_directory(backup_dir)
        actions.append("replaced_processed_with_candidate")
    elif decision in {"keep_existing_processed", "investigate_further"}:
        safe_remove_directory(candidate_dir)
        actions.append("deleted_candidate_directory")
    else:
        raise ValueError(f"Unsupported decision: {decision}")

    safe_remove_directory(legacy_processed_v2_dir)
    if not legacy_processed_v2_dir.exists():
        actions.append("removed_processed_v2_if_present")
    return {"decision": decision, "actions": actions}


def render_comparison_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Processed Comparison Report",
        "",
        f"- Final decision: `{report['final_decision']}`",
        f"- Candidate validation passed: {report['candidate_validation_passed']}",
        f"- Candidate matches M3 removal audit: {report['candidate_matches_m3_removal_audit']}",
        f"- Candidate transaction row count matches expected 6,077,200: {report['candidate_transaction_row_count_matches_expected']}",
        f"- Candidate has no new issues: {report['candidate_has_no_new_issues']}",
        f"- Schema compatible: {report['schema_compatible']}",
        f"- Business totals match: {report['business_totals_match']}",
        "",
        "## Table Comparison",
        "",
    ]
    for table_name, table_report in report["table_comparisons"].items():
        lines.extend(
            [
                f"### {table_name}",
                f"- Row count match: {table_report['row_count_match']}",
                f"- Column match: {table_report['column_match']}",
                f"- Dtype match: {table_report['dtype_match']}",
                f"- Missing values match: {table_report['missing_values_match']}",
                f"- Duplicate key rows match: {table_report['duplicate_key_rows_match']}",
                f"- Placeholder counts match: {table_report['placeholder_counts_match']}",
                f"- Invalid dates match: {table_report['invalid_dates_match']}",
                f"- Invalid numeric values match: {table_report['invalid_numeric_values_match']}",
                f"- Rule failures match: {table_report['rule_failures_match']}",
                "",
            ]
        )
    business = report["business_totals_comparison"]
    lines.extend(
        [
            "## Business Totals",
            "",
            f"- Total quantity match: {business['total_quantity_match']}",
            f"- Total line_total match: {business['total_line_total_match']}",
            f"- Total transaction count match: {business['total_transaction_count_match']}",
            f"- Total row count match: {business['total_rows_match']}",
            f"- Category/subcategory groups changed: {business['category_subcategory_comparison']['changed_group_count']}",
            "",
        ]
    )
    return "\n".join(lines)


def render_final_selection_markdown(report: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# Processed Final Selection",
            "",
            f"- Selected decision: `{report['selected_decision']}`",
            f"- Final processed directory: `{report['final_processed_dir']}`",
            f"- Ready for M2 re-validation: {report['ready_for_m2_revalidation']}",
            f"- Candidate directory retained: {report['candidate_dir_exists_after_run']}",
            f"- Legacy processed_v2 exists: {report['processed_v2_exists_after_run']}",
            f"- Final `data/processed` exists: {report['final_processed_exists']}",
            "",
            "## Why",
            "",
            f"- Reason: {report['selection_reason']}",
            "",
            "## Remaining Risks",
            "",
            *[f"- {risk}" for risk in report["remaining_risks"]],
            "",
        ]
    )


def write_selection_reports(
    comparison_report: dict[str, Any],
    final_selection_report: dict[str, Any],
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "processed_comparison_report.json").write_text(
        json.dumps(comparison_report, indent=2),
        encoding="utf-8",
    )
    (output_dir / "processed_comparison_report.md").write_text(
        render_comparison_markdown(comparison_report),
        encoding="utf-8",
    )
    (output_dir / "processed_final_selection.json").write_text(
        json.dumps(final_selection_report, indent=2),
        encoding="utf-8",
    )
    (output_dir / "processed_final_selection.md").write_text(
        render_final_selection_markdown(final_selection_report),
        encoding="utf-8",
    )


def run_processed_selection(root_dir: Path = ROOT_DIR) -> dict[str, Any]:
    raw_dir = root_dir / "data" / "raw"
    processed_dir = root_dir / "data" / "processed"
    candidate_dir = root_dir / "data" / "_tmp_processed_candidate"
    reports_dir = root_dir / "reports" / "tables"
    contracts = load_validation_contracts(root_dir / "configs" / "data_contracts.yaml")
    raw_transactions_path = raw_dir / "transactions.csv"

    safe_remove_directory(candidate_dir)
    candidate_cleaning_report = run_cleaning_pipeline(
        raw_dir=raw_dir,
        processed_output_dir=candidate_dir,
        report_path=reports_dir / "cleaning_report_candidate.json",
        overwrite=False,
    )
    existing_cleaning_report = load_cleaning_report(root_dir / "reports" / "cleaning_report.json")
    removal_audit_report = load_cleaning_report(reports_dir / "transactions_removed_rows_audit.json") or {}

    table_comparisons: dict[str, Any] = {}
    candidate_has_no_new_issues = True
    schema_compatible = True
    for table_name, contract in contracts.tables.items():
        existing_profile = profile_processed_table(processed_dir / contract.processed_file, contract, raw_dir)
        candidate_profile = profile_processed_table(candidate_dir / contract.processed_file, contract, raw_dir)
        comparison = compare_table_profiles(table_name, existing_profile, candidate_profile)
        table_comparisons[table_name] = comparison
        candidate_has_no_new_issues &= (
            not candidate_profile["required_columns_missing"]
            and candidate_profile["duplicate_key_rows"] <= existing_profile["duplicate_key_rows"]
            and candidate_profile["invalid_dates"] == existing_profile["invalid_dates"]
            and candidate_profile["invalid_numeric_values"] == existing_profile["invalid_numeric_values"]
            and candidate_profile["rule_failures"] == existing_profile["rule_failures"]
        )
        schema_compatible &= comparison["column_match"] and comparison["dtype_match"]

    existing_business = build_transactions_business_totals(
        processed_dir / "transactions.parquet",
        processed_dir / "products.parquet",
    )
    candidate_business = build_transactions_business_totals(
        candidate_dir / "transactions.parquet",
        candidate_dir / "products.parquet",
    )
    business_comparison = compare_business_totals(existing_business, candidate_business)
    business_totals_match = (
        business_comparison["total_quantity_match"]
        and business_comparison["total_line_total_match"]
        and business_comparison["total_transaction_count_match"]
        and business_comparison["total_rows_match"]
        and business_comparison["category_subcategory_comparison"]["changed_group_count"] == 0
    )

    expected_txn_row_count = removal_audit_report.get("summary", {}).get("expected_processed_transaction_row_count")
    candidate_transaction_row_count = table_comparisons["transactions"]["candidate"]["row_count"]
    candidate_matches_m3_removal_audit = (
        removal_audit_report.get("summary", {}).get("explains_current_processed_row_count") is True
        and expected_txn_row_count == candidate_transaction_row_count
    )

    candidate_validation_passed = all(
        not comparison["candidate"]["required_columns_missing"]
        and comparison["candidate"]["duplicate_key_rows"] == 0
        and all(count == 0 for count in comparison["candidate"]["invalid_dates"].values())
        and all(count == 0 for count in comparison["candidate"]["invalid_numeric_values"].values())
        and all(count == 0 for count in comparison["candidate"]["rule_failures"].values())
        for comparison in table_comparisons.values()
    )
    candidate_transaction_row_count_matches_expected = candidate_transaction_row_count == 6_077_200

    comparison_report = {
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "existing_cleaning_report_path": str(root_dir / "reports" / "cleaning_report.json"),
        "candidate_cleaning_report_path": str(reports_dir / "cleaning_report_candidate.json"),
        "candidate_generated_by_safer_cleaner": True,
        "candidate_validation_passed": candidate_validation_passed,
        "candidate_matches_m3_removal_audit": candidate_matches_m3_removal_audit,
        "candidate_transaction_row_count_matches_expected": candidate_transaction_row_count_matches_expected,
        "candidate_has_no_new_issues": candidate_has_no_new_issues,
        "schema_compatible": schema_compatible,
        "business_totals_match": business_totals_match,
        "table_comparisons": table_comparisons,
        "business_totals_comparison": business_comparison,
        "raw_to_processed_reconciliation": {
            "existing": existing_cleaning_report.get("files", {}) if existing_cleaning_report else {},
            "candidate": candidate_cleaning_report.get("files", {}),
            "transactions_removed_rows_audit_summary": removal_audit_report.get("summary", {}),
        },
    }
    comparison_report["final_decision"] = decide_final_selection(comparison_report)

    negative_summary_csv, negative_audit_md, negative_summary = build_negative_line_total_summary(
        raw_transactions_path,
        reports_dir,
    )
    selection_actions = apply_selection_decision(
        decision=comparison_report["final_decision"],
        processed_dir=processed_dir,
        candidate_dir=candidate_dir,
        legacy_processed_v2_dir=LEGACY_PROCESSED_V2_DIR,
    )

    final_selection_report = {
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "selected_decision": comparison_report["final_decision"],
        "selection_reason": (
            "Candidate matches the audited row-removal expectation, preserves all business totals, "
            "and is produced by the safer refactored cleaner without destructive report deletion."
            if comparison_report["final_decision"] == "replace_with_candidate"
            else "Existing processed data was kept because the candidate introduced unexpected differences."
            if comparison_report["final_decision"] == "keep_existing_processed"
            else "Comparison found unresolved differences that require investigation before replacement."
        ),
        "ready_for_m2_revalidation": comparison_report["final_decision"] != "investigate_further",
        "final_processed_dir": str(processed_dir),
        "final_processed_exists": processed_dir.exists(),
        "candidate_dir_exists_after_run": candidate_dir.exists(),
        "processed_v2_exists_after_run": LEGACY_PROCESSED_V2_DIR.exists(),
        "negative_line_total_summary_csv": str(negative_summary_csv),
        "negative_line_total_business_audit_md": str(negative_audit_md),
        "negative_line_total_summary": negative_summary,
        "selection_actions": selection_actions,
        "remaining_risks": [
            "M2 validation should be rerun on the final `data/processed` selection before downstream work resumes.",
            "Negative `line_total` rows remain excluded from forecasting-ready transactions and are only retained via lightweight audit outputs.",
        ],
    }
    write_selection_reports(comparison_report, final_selection_report, reports_dir)
    return {
        "comparison_report": comparison_report,
        "final_selection_report": final_selection_report,
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    result = run_processed_selection()
    print(json.dumps(result["final_selection_report"], indent=2))


if __name__ == "__main__":
    main()
