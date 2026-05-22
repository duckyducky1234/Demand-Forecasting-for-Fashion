from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.schemas import TableContract
from src.data.validate import (
    count_placeholder_values,
    detect_pii_columns,
    evaluate_trust_gate,
    find_duplicate_keys,
    find_invalid_dates,
    find_invalid_numeric_values,
    render_final_markdown_report,
    validate_required_columns,
    validate_table_dataframe,
)


def make_contract(**overrides: object) -> TableContract:
    base = {
        "name": "transactions",
        "raw_file": "transactions.csv",
        "processed_file": "transactions.parquet",
        "required_columns": ["invoice_id", "line", "quantity", "unit_price", "date"],
        "unique_key": [],
        "duplicate_report_key": ["invoice_id", "line"],
        "date_columns": ["date"],
        "numeric_columns": ["quantity", "unit_price"],
        "positive_columns": ["quantity"],
        "non_negative_columns": ["unit_price"],
        "placeholder_checks": {"unknown": ["invoice_id"]},
        "pii_columns": [],
        "raw_to_processed_columns": {},
        "date_order": {},
        "latitude_column": None,
        "longitude_column": None,
    }
    base.update(overrides)
    return TableContract(**base)


def test_missing_required_column() -> None:
    df = pd.DataFrame({"invoice_id": ["A1"], "line": [1], "quantity": [1], "date": ["2024-01-01"]})
    missing = validate_required_columns(df, ["invoice_id", "line", "quantity", "unit_price", "date"])
    assert missing == ["unit_price"]


def test_duplicate_key_detection() -> None:
    df = pd.DataFrame({"invoice_id": ["A1", "A1"], "line": [1, 1], "quantity": [1, 2], "unit_price": [2.0, 2.0], "date": ["2024-01-01", "2024-01-02"]})
    details = find_duplicate_keys(df, ["invoice_id", "line"])
    assert details["duplicate_count"] == 2
    assert details["sample"] == [{"invoice_id": "A1", "line": 1}]


def test_invalid_date_detection() -> None:
    df = pd.DataFrame({"date": ["2024-01-01", "not-a-date"]})
    invalid = find_invalid_dates(df, ["date"])
    assert invalid["date"] == 1


def test_invalid_numeric_value_detection() -> None:
    df = pd.DataFrame({"unit_price": ["12.5", "bad"]})
    invalid = find_invalid_numeric_values(df, ["unit_price"])
    assert invalid["unit_price"] == 1


def test_negative_quantity_and_price_flags() -> None:
    df = pd.DataFrame(
        {
            "invoice_id": ["A1", "A2"],
            "line": [1, 2],
            "quantity": [1, -1],
            "unit_price": [10.0, -5.0],
            "date": ["2024-01-01", "2024-01-02"],
        }
    )
    result = validate_table_dataframe(df, make_contract())
    issue_codes = {issue["code"] for issue in result["issues"]}
    assert "negative_values" in issue_codes
    assert "non_positive_values" in issue_codes


def test_placeholder_counting() -> None:
    df = pd.DataFrame({"invoice_id": ["unknown", "A1", "UNKNOWN"]})
    counts = count_placeholder_values(df, ["invoice_id"], "unknown")
    assert counts["invoice_id"]["count"] == 2
    assert counts["invoice_id"]["level"] == "high"


def test_pii_detection() -> None:
    columns = ["customer_id", "name", "email", "date_of_birth"]
    pii_columns = detect_pii_columns(columns, ["name", "email", "telephone", "date_of_birth"])
    assert pii_columns == ["name", "email", "date_of_birth"]


def test_invalid_discount_date_order() -> None:
    df = pd.DataFrame({"start": ["2024-02-01"], "end": ["2024-01-01"], "discount": [0.1]})
    contract = make_contract(
        name="discounts",
        raw_file="discounts.csv",
        processed_file="discounts.parquet",
        required_columns=["start", "end", "discount"],
        duplicate_report_key=[],
        date_columns=["start", "end"],
        numeric_columns=["discount"],
        positive_columns=[],
        non_negative_columns=["discount"],
        placeholder_checks={},
        date_order={"start": "end"},
    )
    result = validate_table_dataframe(df, contract)
    issue_codes = {issue["code"] for issue in result["issues"]}
    assert "invalid_date_order" in issue_codes


def test_trust_gate_requires_m3_audit_when_missing() -> None:
    table_reports = [{"table": "transactions", "status": "pass", "reconciliation": {"processed_row_count": 6077200}}]
    trust_gate = evaluate_trust_gate(
        root_dir=Path("."),
        table_reports=table_reports,
        removal_audit_report=None,
        processed_comparison_report={},
        processed_final_selection_report={},
    )
    assert trust_gate["status"] == "needs_m3_audit_before_trust"
    assert trust_gate["ready_for_m4"] is False


def test_trust_gate_accepts_valid_m3_and_m35_evidence(tmp_path: Path) -> None:
    (tmp_path / "data" / "processed").mkdir(parents=True)
    table_reports = [
        {"table": "customers", "status": "warn", "reconciliation": {"processed_row_count": 1643306}},
        {"table": "transactions", "status": "warn", "reconciliation": {"processed_row_count": 6077200}},
    ]
    trust_gate = evaluate_trust_gate(
        root_dir=tmp_path,
        table_reports=table_reports,
        removal_audit_report={
            "summary": {
                "explains_current_processed_row_count": True,
                "expected_processed_transaction_row_count": 6077200,
                "current_processed_transaction_row_count": 6077200,
            }
        },
        processed_comparison_report={
            "final_decision": "replace_with_candidate",
            "candidate_validation_passed": True,
            "candidate_matches_m3_removal_audit": True,
            "candidate_transaction_row_count_matches_expected": True,
            "candidate_generated_by_safer_cleaner": True,
            "schema_compatible": True,
            "business_totals_match": True,
        },
        processed_final_selection_report={
            "selected_decision": "replace_with_candidate",
            "final_processed_exists": True,
            "candidate_dir_exists_after_run": False,
            "processed_v2_exists_after_run": False,
        },
    )
    assert trust_gate["status"] == "safe_for_m4_with_warnings"
    assert trust_gate["ready_for_m4"] is True


def test_trust_gate_rejects_mismatched_row_counts(tmp_path: Path) -> None:
    (tmp_path / "data" / "processed").mkdir(parents=True)
    table_reports = [{"table": "transactions", "status": "pass", "reconciliation": {"processed_row_count": 6077200}}]
    trust_gate = evaluate_trust_gate(
        root_dir=tmp_path,
        table_reports=table_reports,
        removal_audit_report={
            "summary": {
                "explains_current_processed_row_count": True,
                "expected_processed_transaction_row_count": 6077199,
                "current_processed_transaction_row_count": 6077200,
            }
        },
        processed_comparison_report={
            "final_decision": "replace_with_candidate",
            "candidate_validation_passed": True,
            "candidate_matches_m3_removal_audit": True,
            "candidate_transaction_row_count_matches_expected": True,
            "candidate_generated_by_safer_cleaner": True,
            "schema_compatible": True,
            "business_totals_match": True,
        },
        processed_final_selection_report={
            "selected_decision": "replace_with_candidate",
            "final_processed_exists": True,
            "candidate_dir_exists_after_run": False,
            "processed_v2_exists_after_run": False,
        },
    )
    assert trust_gate["status"] == "needs_m3_audit_before_trust"
    assert trust_gate["ready_for_m4"] is False


def test_final_status_markdown_mentions_m4_readiness() -> None:
    markdown = render_final_markdown_report(
        {
            "generated_at": "2026-05-12T00:00:00Z",
            "summary": {"table_status_counts": {"pass": 2, "warn": 4, "fail": 0}},
            "trust_gate": {
                "status": "safe_for_m4_with_warnings",
                "ready_for_m4": True,
                "warnings": ["data/raw remains the source of truth."],
                "evidence_issues": [],
            },
            "removal_audit_report": {
                "summary": {
                    "raw_transaction_row_count": 6416827,
                    "current_processed_transaction_row_count": 6077200,
                    "total_removed_rows": 339627,
                    "explains_current_processed_row_count": True,
                }
            },
            "processed_final_selection_report": {
                "selected_decision": "replace_with_candidate",
                "final_processed_exists": True,
                "candidate_dir_exists_after_run": False,
                "processed_v2_exists_after_run": False,
            },
            "tables": [],
        }
    )
    assert "safe_for_m4_with_warnings" in markdown
    assert "data/raw is the source of truth." in markdown
    assert "ready for M4" in markdown
