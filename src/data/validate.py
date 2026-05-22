from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow.parquet as pq

from src.data.schemas import TableContract, ValidationContracts, load_validation_contracts

LOGGER = logging.getLogger(__name__)
FINAL_REPORT_JSON_NAME = "data_validation_report_final_processed.json"
FINAL_REPORT_MD_NAME = "data_validation_report_final_processed.md"


@dataclass(slots=True)
class ValidationIssue:
    severity: str
    code: str
    message: str
    details: dict[str, Any]


def load_cleaning_report(report_path: Path) -> dict[str, Any] | None:
    if not report_path.exists():
        return None
    with report_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_optional_report(report_path: Path) -> dict[str, Any] | None:
    return load_cleaning_report(report_path)


def get_raw_row_count(csv_path: Path, chunksize: int = 250_000) -> int:
    total = 0
    for chunk in pd.read_csv(csv_path, usecols=[0], chunksize=chunksize):
        total += len(chunk)
    return total


def get_raw_columns(csv_path: Path) -> list[str]:
    return list(pd.read_csv(csv_path, nrows=0).columns)


def get_processed_row_count(parquet_path: Path) -> int:
    return pq.ParquetFile(parquet_path).metadata.num_rows


def compute_placeholder_level(count: int, total_rows: int) -> str:
    if total_rows <= 0 or count <= 0:
        return "none"
    ratio = count / total_rows
    if ratio >= 0.1:
        return "high"
    if ratio >= 0.01:
        return "medium"
    return "low"


def detect_pii_columns(columns: list[str], pii_candidates: list[str]) -> list[str]:
    column_set = {column.lower() for column in columns}
    return [column for column in pii_candidates if column.lower() in column_set]


def validate_required_columns(df: pd.DataFrame, required_columns: list[str]) -> list[str]:
    missing = [column for column in required_columns if column not in df.columns]
    return missing


def find_duplicate_keys(df: pd.DataFrame, key_columns: list[str]) -> dict[str, Any]:
    if not key_columns:
        return {"duplicate_count": 0, "sample": []}
    duplicate_mask = df.duplicated(subset=key_columns, keep=False)
    duplicate_count = int(duplicate_mask.sum())
    sample = (
        df.loc[duplicate_mask, key_columns]
        .drop_duplicates()
        .head(5)
        .to_dict(orient="records")
        if duplicate_count
        else []
    )
    return {"duplicate_count": duplicate_count, "sample": sample}


def find_invalid_dates(df: pd.DataFrame, columns: list[str]) -> dict[str, int]:
    results: dict[str, int] = {}
    for column in columns:
        if column not in df.columns:
            continue
        parsed = pd.to_datetime(df[column], errors="coerce")
        invalid = parsed.isna() & df[column].notna()
        results[column] = int(invalid.sum())
    return results


def find_invalid_numeric_values(df: pd.DataFrame, columns: list[str]) -> dict[str, int]:
    results: dict[str, int] = {}
    for column in columns:
        if column not in df.columns:
            continue
        parsed = pd.to_numeric(df[column], errors="coerce")
        invalid = parsed.isna() & df[column].notna()
        results[column] = int(invalid.sum())
    return results


def find_non_positive_values(df: pd.DataFrame, columns: list[str], allow_zero: bool) -> dict[str, int]:
    results: dict[str, int] = {}
    for column in columns:
        if column not in df.columns:
            continue
        parsed = pd.to_numeric(df[column], errors="coerce")
        if allow_zero:
            invalid = parsed < 0
        else:
            invalid = parsed <= 0
        results[column] = int(invalid.fillna(False).sum())
    return results


def find_invalid_date_order(df: pd.DataFrame, start_column: str, end_column: str) -> int:
    start = pd.to_datetime(df[start_column], errors="coerce")
    end = pd.to_datetime(df[end_column], errors="coerce")
    invalid = (start > end) & start.notna() & end.notna()
    return int(invalid.sum())


def find_invalid_lat_long(df: pd.DataFrame, latitude_column: str, longitude_column: str) -> dict[str, int]:
    latitude = pd.to_numeric(df[latitude_column], errors="coerce")
    longitude = pd.to_numeric(df[longitude_column], errors="coerce")
    return {
        "invalid_latitude": int(((latitude < -90) | (latitude > 90) | latitude.isna()).sum()),
        "invalid_longitude": int(((longitude < -180) | (longitude > 180) | longitude.isna()).sum()),
    }


def count_placeholder_values(df: pd.DataFrame, columns: list[str], placeholder: str) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {}
    total_rows = len(df)
    for column in columns:
        if column not in df.columns:
            continue
        normalized = df[column].astype("string").str.strip().str.lower()
        count = int((normalized == placeholder.lower()).sum())
        results[column] = {
            "count": count,
            "level": compute_placeholder_level(count=count, total_rows=total_rows),
        }
    return results


def gather_schema_details(df: pd.DataFrame) -> dict[str, str]:
    return {column: str(dtype) for column, dtype in df.dtypes.items()}


def build_issue(severity: str, code: str, message: str, **details: Any) -> ValidationIssue:
    return ValidationIssue(severity=severity, code=code, message=message, details=details)


def has_hard_failures(table_reports: list[dict[str, Any]]) -> bool:
    return any(report["status"] == "fail" for report in table_reports)


def has_warnings(table_reports: list[dict[str, Any]]) -> bool:
    return any(report["status"] == "warn" for report in table_reports)


def validate_table_dataframe(
    df: pd.DataFrame,
    contract: TableContract,
    raw_row_count: int | None = None,
    processed_row_count: int | None = None,
    cleaning_report_entry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    issues: list[ValidationIssue] = []

    missing_columns = validate_required_columns(df, contract.required_columns)
    if missing_columns:
        issues.append(
            build_issue(
                "error",
                "missing_required_columns",
                "Processed table is missing required columns.",
                missing_columns=missing_columns,
            )
        )

    duplicate_key_details = {"duplicate_count": 0, "sample": []}
    if contract.key_columns and all(column in df.columns for column in contract.key_columns):
        duplicate_key_details = find_duplicate_keys(df, contract.key_columns)
        if duplicate_key_details["duplicate_count"]:
            severity = "warning" if contract.duplicate_report_key else "error"
            issues.append(
                build_issue(
                    severity,
                    "duplicate_keys",
                    "Key uniqueness check found duplicates.",
                    key_columns=contract.key_columns,
                    **duplicate_key_details,
                )
            )

    invalid_dates = find_invalid_dates(df, contract.date_columns)
    bad_date_columns = {column: count for column, count in invalid_dates.items() if count}
    if bad_date_columns:
        issues.append(
            build_issue(
                "error",
                "invalid_dates",
                "Date parsing failed for one or more columns.",
                invalid_counts=bad_date_columns,
            )
        )

    invalid_numeric = find_invalid_numeric_values(df, contract.numeric_columns)
    bad_numeric_columns = {column: count for column, count in invalid_numeric.items() if count}
    if bad_numeric_columns:
        issues.append(
            build_issue(
                "error",
                "invalid_numeric_values",
                "Numeric parsing failed for one or more columns.",
                invalid_counts=bad_numeric_columns,
            )
        )

    non_negative_failures = find_non_positive_values(df, contract.non_negative_columns, allow_zero=True)
    bad_non_negative = {column: count for column, count in non_negative_failures.items() if count}
    if bad_non_negative:
        issues.append(
            build_issue(
                "error",
                "negative_values",
                "Non-negative value rule failed.",
                invalid_counts=bad_non_negative,
            )
        )

    positive_failures = find_non_positive_values(df, contract.positive_columns, allow_zero=False)
    bad_positive = {column: count for column, count in positive_failures.items() if count}
    if bad_positive:
        issues.append(
            build_issue(
                "error",
                "non_positive_values",
                "Positive value rule failed.",
                invalid_counts=bad_positive,
            )
        )

    date_order_failures: dict[str, int] = {}
    for start_column, end_column in contract.date_order.items():
        if start_column in df.columns and end_column in df.columns:
            failure_count = find_invalid_date_order(df, start_column, end_column)
            if failure_count:
                date_order_failures[f"{start_column}_lte_{end_column}"] = failure_count
    if date_order_failures:
        issues.append(
            build_issue(
                "error",
                "invalid_date_order",
                "Date ordering rule failed.",
                invalid_counts=date_order_failures,
            )
        )

    lat_long_failures: dict[str, int] = {}
    if (
        contract.latitude_column
        and contract.longitude_column
        and contract.latitude_column in df.columns
        and contract.longitude_column in df.columns
    ):
        lat_long_failures = find_invalid_lat_long(df, contract.latitude_column, contract.longitude_column)
        bad_lat_long = {column: count for column, count in lat_long_failures.items() if count}
        if bad_lat_long:
            issues.append(
                build_issue(
                    "error",
                    "invalid_coordinates",
                    "Latitude or longitude values are outside valid ranges.",
                    invalid_counts=bad_lat_long,
                )
            )

    placeholder_counts = {
        placeholder: count_placeholder_values(df, columns, placeholder)
        for placeholder, columns in contract.placeholder_checks.items()
    }
    for placeholder, results in placeholder_counts.items():
        warned = {column: info for column, info in results.items() if info["count"] > 0}
        if warned:
            issues.append(
                build_issue(
                    "warning",
                    "placeholder_values",
                    f'Placeholder value "{placeholder}" found in processed data.',
                    placeholder=placeholder,
                    columns=warned,
                )
            )

    pii_columns_found = detect_pii_columns(list(df.columns), contract.pii_columns)

    reconciliation: dict[str, Any] = {
        "raw_row_count": raw_row_count,
        "processed_row_count": processed_row_count if processed_row_count is not None else len(df),
        "row_count_difference": None,
        "cleaning_report_before_rows": None,
        "cleaning_report_after_rows": None,
        "cleaning_report_removed_rows": None,
        "cleaning_report_row_count_match": None,
    }
    if raw_row_count is not None and reconciliation["processed_row_count"] is not None:
        reconciliation["row_count_difference"] = raw_row_count - reconciliation["processed_row_count"]
    if cleaning_report_entry:
        reconciliation["cleaning_report_before_rows"] = cleaning_report_entry.get("before_rows")
        reconciliation["cleaning_report_after_rows"] = cleaning_report_entry.get("after_rows")
        reconciliation["cleaning_report_removed_rows"] = cleaning_report_entry.get("removed_rows")
        expected_after = cleaning_report_entry.get("after_rows")
        actual_after = reconciliation["processed_row_count"]
        reconciliation["cleaning_report_row_count_match"] = expected_after == actual_after
        if expected_after is not None and actual_after != expected_after:
            issues.append(
                build_issue(
                    "warning",
                    "cleaning_report_mismatch",
                    "Processed row count does not match the historical cleaning report.",
                    expected_after_rows=expected_after,
                    actual_after_rows=actual_after,
                )
            )

    status = "pass"
    if any(issue.severity == "error" for issue in issues):
        status = "fail"
    elif issues:
        status = "warn"

    return {
        "table": contract.name,
        "status": status,
        "row_count": len(df),
        "schema": gather_schema_details(df),
        "duplicate_key_details": duplicate_key_details,
        "invalid_dates": invalid_dates,
        "invalid_numeric_values": invalid_numeric,
        "non_negative_failures": non_negative_failures,
        "positive_failures": positive_failures,
        "lat_long_failures": lat_long_failures,
        "placeholder_counts": placeholder_counts,
        "pii_columns_found": pii_columns_found,
        "pii_policy_targets": ["marts", "api_responses", "dashboard", "chatbot"],
        "reconciliation": reconciliation,
        "issues": [asdict(issue) for issue in issues],
    }


def get_cleaning_report_entry(cleaning_report: dict[str, Any] | None, raw_file_name: str) -> dict[str, Any] | None:
    if not cleaning_report:
        return None
    return cleaning_report.get("files", {}).get(raw_file_name)


def validate_table_from_files(
    root_dir: Path,
    contract: TableContract,
    cleaning_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    raw_path = root_dir / "data" / "raw" / contract.raw_file
    processed_path = root_dir / "data" / "processed" / contract.processed_file

    processed_df = pd.read_parquet(processed_path)
    raw_columns = get_raw_columns(raw_path)
    raw_row_count = get_raw_row_count(raw_path)
    processed_row_count = get_processed_row_count(processed_path)
    cleaning_report_entry = get_cleaning_report_entry(cleaning_report, contract.raw_file)

    result = validate_table_dataframe(
        processed_df,
        contract=contract,
        raw_row_count=raw_row_count,
        processed_row_count=processed_row_count,
        cleaning_report_entry=cleaning_report_entry,
    )
    expected_raw_columns = list(contract.raw_to_processed_columns.keys())
    result["raw_column_check"] = {
        "expected": expected_raw_columns,
        "actual": raw_columns,
        "missing": [column for column in expected_raw_columns if column not in raw_columns],
        "unexpected": [column for column in raw_columns if column not in expected_raw_columns],
    }
    if result["raw_column_check"]["missing"] or result["raw_column_check"]["unexpected"]:
        result["issues"].append(
            asdict(
                build_issue(
                    "warning",
                    "raw_schema_mismatch",
                    "Raw CSV header does not match the configured contract exactly.",
                    **result["raw_column_check"],
                )
            )
        )
        if result["status"] == "pass":
            result["status"] = "warn"
    result["raw_file"] = str(raw_path)
    result["processed_file"] = str(processed_path)
    result["expected_raw_columns"] = expected_raw_columns
    result["expected_processed_columns"] = list(contract.raw_to_processed_columns.values())
    return result


def build_summary(table_reports: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts = {"pass": 0, "warn": 0, "fail": 0}
    for report in table_reports:
        status_counts[report["status"]] += 1
    overall_status = "safe"
    row_count_reduction_detected = any(
        (report["reconciliation"].get("row_count_difference") or 0) != 0 for report in table_reports
    )
    historical_removals_detected = any(
        (report["reconciliation"].get("cleaning_report_removed_rows") or 0) > 0 for report in table_reports
    )
    if status_counts["fail"] or row_count_reduction_detected or historical_removals_detected:
        overall_status = "needs_m3_audit_before_trust"
    elif status_counts["warn"]:
        overall_status = "unsafe_for_downstream_exposure"
    return {
        "overall_status": overall_status,
        "table_status_counts": status_counts,
        "tables_with_errors": [report["table"] for report in table_reports if report["status"] == "fail"],
        "tables_with_warnings": [report["table"] for report in table_reports if report["status"] == "warn"],
    }


def evaluate_trust_gate(
    root_dir: Path,
    table_reports: list[dict[str, Any]],
    removal_audit_report: dict[str, Any] | None,
    processed_comparison_report: dict[str, Any] | None,
    processed_final_selection_report: dict[str, Any] | None,
) -> dict[str, Any]:
    evidence_issues: list[str] = []
    warnings: list[str] = []

    if has_hard_failures(table_reports):
        return {
            "status": "unsafe",
            "ready_for_m4": False,
            "evidence_consistent": False,
            "evidence_issues": ["Hard validation failures remain in processed tables."],
            "warnings": warnings,
        }

    if removal_audit_report is None:
        return {
            "status": "needs_m3_audit_before_trust",
            "ready_for_m4": False,
            "evidence_consistent": False,
            "evidence_issues": ["Missing M3 transactions removal audit report."],
            "warnings": warnings,
        }

    if processed_comparison_report is None or processed_final_selection_report is None:
        return {
            "status": "needs_m3_audit_before_trust",
            "ready_for_m4": False,
            "evidence_consistent": False,
            "evidence_issues": ["Missing M3.5 processed comparison or final selection report."],
            "warnings": warnings,
        }

    removal_summary = removal_audit_report.get("summary", {})
    comparison_decision = processed_comparison_report.get("final_decision")
    selection_decision = processed_final_selection_report.get("selected_decision")
    transactions_report = next((report for report in table_reports if report["table"] == "transactions"), None)
    transactions_row_count = transactions_report["reconciliation"]["processed_row_count"] if transactions_report else None
    expected_row_count = removal_summary.get("expected_processed_transaction_row_count")
    current_row_count = removal_summary.get("current_processed_transaction_row_count")
    processed_dir = root_dir / "data" / "processed"
    candidate_dir = root_dir / "data" / "_tmp_processed_candidate"
    processed_v2_dir = root_dir / "data" / "processed_v2"

    if removal_summary.get("explains_current_processed_row_count") is not True:
        evidence_issues.append("M3 removal audit does not explain the current processed transaction row count.")
    if current_row_count != expected_row_count:
        evidence_issues.append("M3 removal audit current and expected processed transaction row counts do not match.")
    if transactions_row_count != expected_row_count:
        evidence_issues.append("Validated processed transactions row count does not match the M3 audited expectation.")
    if comparison_decision not in {"replace_with_candidate", "keep_existing_processed"}:
        evidence_issues.append("Processed comparison report did not conclude with a trusted final decision.")
    if selection_decision not in {"replace_with_candidate", "keep_existing_processed"}:
        evidence_issues.append("Processed final selection report did not conclude with a trusted decision.")
    if comparison_decision != selection_decision:
        evidence_issues.append("Processed comparison and final selection reports disagree on the final decision.")
    if processed_final_selection_report.get("final_processed_exists") is not True or not processed_dir.exists():
        evidence_issues.append("Final processed directory is missing after M3.5 selection.")
    if processed_final_selection_report.get("candidate_dir_exists_after_run") is True or candidate_dir.exists():
        evidence_issues.append("Temporary candidate processed directory still exists.")
    if processed_final_selection_report.get("processed_v2_exists_after_run") is True or processed_v2_dir.exists():
        evidence_issues.append("Legacy processed_v2 directory still exists.")
    if processed_comparison_report.get("candidate_validation_passed") is not True:
        evidence_issues.append("Processed comparison report says the candidate validation did not pass.")
    if processed_comparison_report.get("candidate_matches_m3_removal_audit") is not True:
        evidence_issues.append("Processed comparison report says the candidate does not match the M3 removal audit.")
    if processed_comparison_report.get("candidate_transaction_row_count_matches_expected") is not True:
        evidence_issues.append("Processed comparison report says the candidate transaction row count does not match expectation.")
    if processed_comparison_report.get("candidate_generated_by_safer_cleaner") is not True:
        evidence_issues.append("Processed comparison report does not confirm the safer cleaner was used.")
    if processed_comparison_report.get("schema_compatible") is not True:
        evidence_issues.append("Processed comparison report shows schema incompatibility.")
    if processed_comparison_report.get("business_totals_match") is not True:
        evidence_issues.append("Processed comparison report shows business totals mismatch.")

    if has_warnings(table_reports):
        warnings.append("Processed data still contains non-critical validation warnings such as placeholders or PII exposure constraints.")
    warnings.append("data/raw remains the source of truth.")
    warnings.append("Negative line_total rows are excluded from the demand table because they are negative revenue transactions, likely returns, refunds, or corrections.")
    warnings.append("Customer PII columns exist in processed source tables and must not be exposed to marts, API responses, dashboards, or chatbot outputs.")

    if evidence_issues:
        return {
            "status": "needs_m3_audit_before_trust",
            "ready_for_m4": False,
            "evidence_consistent": False,
            "evidence_issues": evidence_issues,
            "warnings": warnings,
        }

    status = "safe_for_m4_with_warnings" if has_warnings(table_reports) else "safe_for_m4"
    return {
        "status": status,
        "ready_for_m4": True,
        "evidence_consistent": True,
        "evidence_issues": evidence_issues,
        "warnings": warnings,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    lines = [
        "# Data Validation Report",
        "",
        f"- Overall status: `{report['summary']['overall_status']}`",
        f"- Generated at: `{report['generated_at']}`",
        "",
        "## Summary",
        "",
        f"- Pass tables: {report['summary']['table_status_counts']['pass']}",
        f"- Warn tables: {report['summary']['table_status_counts']['warn']}",
        f"- Fail tables: {report['summary']['table_status_counts']['fail']}",
        "",
    ]

    cleaning_report = report.get("cleaning_report") or {}
    txn_entry = cleaning_report.get("files", {}).get("transactions.csv") if cleaning_report else None
    if txn_entry:
        lines.extend(
            [
                "## Historical Cleaning Context",
                "",
                f"- Historical transaction rows removed: {txn_entry.get('removed_rows')}",
                f"- Historical raw transaction rows: {txn_entry.get('before_rows')}",
                f"- Historical processed transaction rows: {txn_entry.get('after_rows')}",
                "",
            ]
        )

    for table_report in report["tables"]:
        lines.extend(
            [
                f"## {table_report['table']}",
                "",
                f"- Status: `{table_report['status']}`",
                f"- Raw rows: {table_report['reconciliation']['raw_row_count']}",
                f"- Processed rows: {table_report['reconciliation']['processed_row_count']}",
                f"- Row count difference: {table_report['reconciliation']['row_count_difference']}",
                f"- Cleaning report match: {table_report['reconciliation']['cleaning_report_row_count_match']}",
            ]
        )
        if table_report["pii_columns_found"]:
            lines.append(
                f"- PII columns: {', '.join(table_report['pii_columns_found'])} "
                f"(forbidden for {', '.join(table_report['pii_policy_targets'])})"
            )
        duplicate_count = table_report["duplicate_key_details"]["duplicate_count"]
        if duplicate_count:
            lines.append(f"- Duplicate key rows flagged: {duplicate_count}")
        for placeholder, columns in table_report["placeholder_counts"].items():
            placeholder_items = [
                f"{column}={info['count']} ({info['level']})"
                for column, info in columns.items()
                if info["count"] > 0
            ]
            if placeholder_items:
                lines.append(
                    f'- Placeholder "{placeholder}": ' + ", ".join(placeholder_items)
                )
        if table_report["issues"]:
            lines.append("- Issues:")
            for issue in table_report["issues"]:
                lines.append(f"  - [{issue['severity']}] {issue['code']}: {issue['message']}")
        lines.append("")
    return "\n".join(lines)


def render_final_markdown_report(report: dict[str, Any]) -> str:
    trust_gate = report["trust_gate"]
    lines = [
        "# Final Processed Data Validation Report",
        "",
        f"- Final status: `{trust_gate['status']}`",
        f"- Ready for M4: {trust_gate['ready_for_m4']}",
        f"- Generated at: `{report['generated_at']}`",
        "",
        "## Trust Context",
        "",
        "- data/raw is the source of truth.",
        "- Final data/processed was regenerated by the safer cleaner introduced in M3/M3.5.",
        "- Historical transaction removals are explained by the M3 audit evidence.",
        "- Negative line_total rows are excluded from demand forecasting because they are negative revenue transactions, likely returns, refunds, or corrections.",
        "- Customer PII must not be exposed to marts, API responses, dashboards, or chatbot outputs.",
        f"- Final data/processed is {'ready' if trust_gate['ready_for_m4'] else 'not ready'} for M4.",
        "",
        "## Summary",
        "",
        f"- Pass tables: {report['summary']['table_status_counts']['pass']}",
        f"- Warn tables: {report['summary']['table_status_counts']['warn']}",
        f"- Fail tables: {report['summary']['table_status_counts']['fail']}",
        "",
    ]
    if report.get("removal_audit_report"):
        removal_summary = report["removal_audit_report"]["summary"]
        lines.extend(
            [
                "## M3 Evidence",
                "",
                f"- Raw transaction rows: {removal_summary.get('raw_transaction_row_count')}",
                f"- Final processed transaction rows: {removal_summary.get('current_processed_transaction_row_count')}",
                f"- Removed rows: {removal_summary.get('total_removed_rows')}",
                f"- Removals explained: {removal_summary.get('explains_current_processed_row_count')}",
                "",
            ]
        )
    if report.get("processed_final_selection_report"):
        selection = report["processed_final_selection_report"]
        lines.extend(
            [
                "## M3.5 Evidence",
                "",
                f"- Final processed selection decision: `{selection.get('selected_decision')}`",
                f"- Final processed exists: {selection.get('final_processed_exists')}",
                f"- Candidate retained: {selection.get('candidate_dir_exists_after_run')}",
                f"- processed_v2 exists: {selection.get('processed_v2_exists_after_run')}",
                "",
            ]
        )
    if trust_gate["warnings"]:
        lines.extend(["## Warnings", ""])
        for warning in trust_gate["warnings"]:
            lines.append(f"- {warning}")
        lines.append("")
    if trust_gate["evidence_issues"]:
        lines.extend(["## Evidence Issues", ""])
        for issue in trust_gate["evidence_issues"]:
            lines.append(f"- {issue}")
        lines.append("")
    for table_report in report["tables"]:
        lines.extend(
            [
                f"## {table_report['table']}",
                "",
                f"- Status: `{table_report['status']}`",
                f"- Raw rows: {table_report['reconciliation']['raw_row_count']}",
                f"- Processed rows: {table_report['reconciliation']['processed_row_count']}",
            ]
        )
        if table_report["pii_columns_found"]:
            lines.append(f"- PII columns: {', '.join(table_report['pii_columns_found'])}")
        for placeholder, columns in table_report["placeholder_counts"].items():
            placeholder_items = [
                f"{column}={info['count']} ({info['level']})"
                for column, info in columns.items()
                if info["count"] > 0
            ]
            if placeholder_items:
                lines.append(f'- Placeholder "{placeholder}": ' + ", ".join(placeholder_items))
        lines.append("")
    return "\n".join(lines)


def write_report_outputs(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "data_validation_report.json"
    markdown_path = output_dir / "data_validation_report.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    markdown_path.write_text(render_markdown_report(report), encoding="utf-8")
    return json_path, markdown_path


def write_final_report_outputs(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / FINAL_REPORT_JSON_NAME
    markdown_path = output_dir / FINAL_REPORT_MD_NAME
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    markdown_path.write_text(render_final_markdown_report(report), encoding="utf-8")
    return json_path, markdown_path


def run_validation(root_dir: Path) -> dict[str, Any]:
    config_path = root_dir / "configs" / "data_contracts.yaml"
    contracts: ValidationContracts = load_validation_contracts(config_path)
    cleaning_report = load_cleaning_report(root_dir / "reports" / "cleaning_report.json")
    removal_audit_report = load_optional_report(root_dir / "reports" / "tables" / "transactions_removed_rows_audit.json")
    processed_comparison_report = load_optional_report(root_dir / "reports" / "tables" / "processed_comparison_report.json")
    processed_final_selection_report = load_optional_report(root_dir / "reports" / "tables" / "processed_final_selection.json")

    table_reports = []
    for contract in contracts.tables.values():
        LOGGER.info("Validating %s", contract.name)
        table_reports.append(validate_table_from_files(root_dir, contract, cleaning_report))

    report = {
        "generated_at": pd.Timestamp.utcnow().isoformat(),
        "summary": build_summary(table_reports),
        "pii_policy": contracts.pii_policy,
        "cleaning_report": cleaning_report,
        "removal_audit_report": removal_audit_report,
        "processed_comparison_report": processed_comparison_report,
        "processed_final_selection_report": processed_final_selection_report,
        "tables": table_reports,
    }
    report["trust_gate"] = evaluate_trust_gate(
        root_dir=root_dir,
        table_reports=table_reports,
        removal_audit_report=removal_audit_report,
        processed_comparison_report=processed_comparison_report,
        processed_final_selection_report=processed_final_selection_report,
    )
    report["summary"]["overall_status"] = report["trust_gate"]["status"]
    write_report_outputs(report, root_dir / "reports" / "tables")
    write_final_report_outputs(report, root_dir / "reports" / "tables")
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    root_dir = Path(__file__).resolve().parents[2]
    report = run_validation(root_dir)
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
