from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.processed_selection import (
    apply_selection_decision,
    compare_business_totals,
    decide_final_selection,
)


def test_decide_replace_with_candidate_when_candidate_is_equal_and_safer() -> None:
    decision = decide_final_selection(
        {
            "candidate_validation_passed": True,
            "candidate_matches_m3_removal_audit": True,
            "candidate_transaction_row_count_matches_expected": True,
            "candidate_has_no_new_issues": True,
            "business_totals_match": True,
            "schema_compatible": True,
            "candidate_generated_by_safer_cleaner": True,
        }
    )
    assert decision == "replace_with_candidate"


def test_decide_investigate_when_business_totals_differ() -> None:
    decision = decide_final_selection(
        {
            "candidate_validation_passed": True,
            "candidate_matches_m3_removal_audit": True,
            "candidate_transaction_row_count_matches_expected": True,
            "candidate_has_no_new_issues": True,
            "business_totals_match": False,
            "schema_compatible": True,
            "candidate_generated_by_safer_cleaner": True,
        }
    )
    assert decision == "investigate_further"


def test_apply_replace_with_candidate_keeps_single_processed_directory(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    candidate_dir = tmp_path / "_tmp_processed_candidate"
    legacy_dir = tmp_path / "processed_v2"
    processed_dir.mkdir()
    candidate_dir.mkdir()
    legacy_dir.mkdir()
    (processed_dir / "old.txt").write_text("old", encoding="utf-8")
    (candidate_dir / "new.txt").write_text("new", encoding="utf-8")
    (legacy_dir / "legacy.txt").write_text("legacy", encoding="utf-8")

    result = apply_selection_decision("replace_with_candidate", processed_dir, candidate_dir, legacy_dir)

    assert result["decision"] == "replace_with_candidate"
    assert processed_dir.exists()
    assert (processed_dir / "new.txt").exists()
    assert not candidate_dir.exists()
    assert not legacy_dir.exists()


def test_apply_keep_existing_removes_candidate_only(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    candidate_dir = tmp_path / "_tmp_processed_candidate"
    legacy_dir = tmp_path / "processed_v2"
    processed_dir.mkdir()
    candidate_dir.mkdir()
    (processed_dir / "old.txt").write_text("old", encoding="utf-8")
    (candidate_dir / "new.txt").write_text("new", encoding="utf-8")

    result = apply_selection_decision("keep_existing_processed", processed_dir, candidate_dir, legacy_dir)

    assert result["decision"] == "keep_existing_processed"
    assert processed_dir.exists()
    assert (processed_dir / "old.txt").exists()
    assert not candidate_dir.exists()
    assert not legacy_dir.exists()


def test_compare_business_totals_tolerates_small_float_noise() -> None:
    existing = {
        "total_quantity": 10.0,
        "total_line_total": 100.0,
        "total_transaction_count": 5,
        "total_rows": 8,
        "category_subcategory_totals": pd.DataFrame(
            {"category": ["a"], "sub_category": ["b"], "total_quantity": [10.0], "total_line_total": [100.0], "total_rows": [8]}
        ),
    }
    candidate = {
        "total_quantity": 10.0 + 1e-7,
        "total_line_total": 100.0 + 1e-7,
        "total_transaction_count": 5,
        "total_rows": 8,
        "category_subcategory_totals": pd.DataFrame(
            {"category": ["a"], "sub_category": ["b"], "total_quantity": [10.0], "total_line_total": [100.0 + 1e-7], "total_rows": [8]}
        ),
    }
    comparison = compare_business_totals(existing, candidate)
    assert comparison["total_quantity_match"] is True
    assert comparison["total_line_total_match"] is True
    assert comparison["category_subcategory_comparison"]["changed_group_count"] == 0
