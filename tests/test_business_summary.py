from __future__ import annotations

import pandas as pd

from src.analytics.business_summary import assert_no_pii_columns


def test_no_pii_columns_guard() -> None:
    safe_df = pd.DataFrame({"category": ["tops"], "sub_category": ["tee"]})
    assert_no_pii_columns(safe_df, "safe_df")


def test_no_pii_columns_guard_raises_for_customer_fields() -> None:
    pii_df = pd.DataFrame({"category": ["tops"], "email": ["user@example.com"]})
    try:
        assert_no_pii_columns(pii_df, "pii_df")
    except ValueError as exc:
        assert "forbidden PII columns" in str(exc)
    else:
        raise AssertionError("Expected PII guard to raise a ValueError.")
