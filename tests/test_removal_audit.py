from __future__ import annotations

import pandas as pd

from src.data.removal_audit import (
    classify_duplicate_across_chunks,
    classify_transaction_chunk_for_removal,
    enrich_removed_rows_for_output,
    prepare_transaction_chunk,
)


def make_transactions_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Invoice ID": ["INV-1", None, "INV-3", "INV-4", "INV-5", "INV-6", "INV-6"],
            "Line": [1, 2, 3, 4, 5, 6, 6],
            "Customer ID": [101, 102, None, 104, 105, 106, 106],
            "Product ID": [201, 202, 203, 204, 205, 206, 206],
            "Size": ["S", "M", "L", "XL", "S", "M", "M"],
            "Color": ["Red", "Blue", "Green", "Black", "White", "Blue", "Blue"],
            "Unit Price": [10.0, 11.0, 12.0, -1.0, 14.0, 15.0, 15.0],
            "Quantity": [1, 1, 1, 1, 0, 1, 1],
            "Date": ["2024-01-01", "2024-01-02", "bad-date", "2024-01-04", "2024-01-05", "2024-01-06", "2024-01-06"],
            "Discount": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "Line Total": [10.0, 11.0, 12.0, 13.0, -1.0, 15.0, 15.0],
            "Store ID": [1, 1, 1, 1, 1, 1, 1],
            "Employee ID": [11, 12, 13, 14, 15, 16, 16],
            "Currency": ["USD"] * 7,
            "Currency Symbol": ["$"] * 7,
            "SKU": ["A", "B", "C", "D", "E", "F", "F"],
            "Transaction Type": ["Sale"] * 7,
            "Payment Method": ["Card"] * 7,
            "Invoice Total": [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 15.0],
        }
    )


def test_missing_invoice_id_detected_before_fill() -> None:
    prepared = prepare_transaction_chunk(make_transactions_df().iloc[[1]], row_number_start=1)
    audited, _ = classify_transaction_chunk_for_removal(prepared)
    assert bool(audited.iloc[0]["reason_missing_invoice_id"]) is True


def test_missing_required_keys_and_invalid_date_detected() -> None:
    prepared = prepare_transaction_chunk(make_transactions_df().iloc[[2]], row_number_start=1)
    audited, _ = classify_transaction_chunk_for_removal(prepared)
    row = audited.iloc[0]
    assert bool(row["reason_missing_customer_id"]) is True
    assert bool(row["reason_invalid_date"]) is True


def test_zero_or_negative_quantity_and_negative_values_detected() -> None:
    prepared = prepare_transaction_chunk(make_transactions_df().iloc[[3, 4]], row_number_start=1)
    audited, _ = classify_transaction_chunk_for_removal(prepared)
    assert bool(audited.iloc[0]["reason_unit_price_negative"]) is True
    assert bool(audited.iloc[1]["reason_quantity_zero_or_negative"]) is True
    assert bool(audited.iloc[1]["reason_line_total_negative"]) is True


def test_duplicate_rows_within_chunk_detected() -> None:
    prepared = prepare_transaction_chunk(make_transactions_df().iloc[[5, 6]], row_number_start=1)
    audited, cleaned = classify_transaction_chunk_for_removal(prepared)
    assert bool(audited.iloc[1]["reason_duplicate_within_file"]) is True
    assert len(cleaned) == 1


def test_multiple_reasons_are_counted() -> None:
    df = pd.DataFrame(
        {
            "Invoice ID": [None],
            "Line": [1],
            "Customer ID": [101],
            "Product ID": [201],
            "Size": ["S"],
            "Color": ["Red"],
            "Unit Price": [-1.0],
            "Quantity": [0],
            "Date": ["bad-date"],
            "Discount": [0.0],
            "Line Total": [-5.0],
            "Store ID": [1],
            "Employee ID": [11],
            "Currency": ["USD"],
            "Currency Symbol": ["$"],
            "SKU": ["A"],
            "Transaction Type": ["Sale"],
            "Payment Method": ["Card"],
            "Invoice Total": [0.0],
        }
    )
    prepared = prepare_transaction_chunk(df, row_number_start=1)
    audited, _ = classify_transaction_chunk_for_removal(prepared)
    removed = enrich_removed_rows_for_output(audited)
    assert removed.iloc[0]["reason_count"] >= 4
    assert bool(removed.iloc[0]["reason_multiple_reasons"]) is True


def test_duplicate_across_chunks_detected() -> None:
    df = make_transactions_df().iloc[[0]]
    prepared = prepare_transaction_chunk(df, row_number_start=1)
    _, cleaned = classify_transaction_chunk_for_removal(prepared)
    seen_hashes: set[int] = set()
    first_mask, seen_hashes = classify_duplicate_across_chunks(cleaned, seen_hashes)
    second_mask, _ = classify_duplicate_across_chunks(cleaned, seen_hashes)
    assert bool(first_mask.iloc[0]) is False
    assert bool(second_mask.iloc[0]) is True
