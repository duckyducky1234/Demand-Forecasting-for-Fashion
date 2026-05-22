from __future__ import annotations

import pandas as pd

from src.data.clean import clean_transactions


def test_clean_transactions_fills_invoice_id_and_drops_invalid_rows() -> None:
    df = pd.DataFrame(
        {
            "Invoice ID": [None, "INV-2"],
            "Line": [1, 2],
            "Customer ID": [101, 102],
            "Product ID": [201, 202],
            "Size": [None, "M"],
            "Color": [None, "Blue"],
            "Unit Price": [10.0, 12.0],
            "Quantity": [1, 1],
            "Date": ["2024-01-01", "2024-01-02"],
            "Discount": [0.0, 0.0],
            "Line Total": [10.0, 12.0],
            "Store ID": [1, 1],
            "Employee ID": [11, 12],
            "Currency": ["USD", "USD"],
            "Currency Symbol": ["$", "$"],
            "SKU": ["A", "B"],
            "Transaction Type": ["Sale", "Sale"],
            "Payment Method": ["Card", "Cash"],
            "Invoice Total": [10.0, 12.0],
        }
    )
    cleaned = clean_transactions(df)
    assert len(cleaned) == 2
    assert cleaned["invoice_id"].tolist()[0] == "unknown"
    assert cleaned["size"].tolist()[0] == "unknown"
    assert cleaned["color"].tolist()[0] == "unknown"


def test_clean_transactions_removes_non_positive_quantity_and_negative_totals() -> None:
    df = pd.DataFrame(
        {
            "Invoice ID": ["INV-1", "INV-2", "INV-3"],
            "Line": [1, 2, 3],
            "Customer ID": [101, 102, 103],
            "Product ID": [201, 202, 203],
            "Size": ["S", "M", "L"],
            "Color": ["Red", "Blue", "Green"],
            "Unit Price": [10.0, -1.0, 5.0],
            "Quantity": [1, 0, 1],
            "Date": ["2024-01-01", "2024-01-02", "2024-01-03"],
            "Discount": [0.0, 0.0, 0.0],
            "Line Total": [10.0, 0.0, -5.0],
            "Store ID": [1, 1, 1],
            "Employee ID": [11, 12, 13],
            "Currency": ["USD", "USD", "USD"],
            "Currency Symbol": ["$", "$", "$"],
            "SKU": ["A", "B", "C"],
            "Transaction Type": ["Sale", "Sale", "Sale"],
            "Payment Method": ["Card", "Cash", "Card"],
            "Invoice Total": [10.0, 0.0, -5.0],
        }
    )
    cleaned = clean_transactions(df)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["invoice_id"] == "inv-1"

