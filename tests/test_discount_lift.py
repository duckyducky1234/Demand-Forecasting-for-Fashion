from __future__ import annotations

import pandas as pd

from src.analytics.discount_lift import build_discount_lift_outputs
from src.analytics.price_analysis import label_price_tier


def make_fact() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "week_start": pd.to_datetime(
                ["2024-01-01", "2024-01-01", "2024-01-08", "2024-01-08", "2024-01-15", "2024-01-15"]
            ),
            "month_start": pd.to_datetime(["2024-01-01"] * 6),
            "category": ["tops", "tops", "tops", "tops", "bottoms", "bottoms"],
            "sub_category": ["tee", "tee", "tee", "tee", "jeans", "jeans"],
            "unit_price": [10.0, 10.0, 10.0, 10.0, 20.0, 20.0],
            "quantity": [10, 5, 12, 6, 8, 8],
            "discount": [0.0, 0.2, 0.0, 0.2, 0.0, 0.0],
            "gross_revenue": [100.0, 50.0, 120.0, 60.0, 160.0, 160.0],
            "discount_amount": [0.0, 10.0, 0.0, 12.0, 0.0, 0.0],
            "line_total": [100.0, 40.0, 120.0, 48.0, 160.0, 160.0],
            "gross_margin_estimate": [50.0, 12.0, 60.0, 15.0, 80.0, 80.0],
        }
    )


def test_discount_lift_calculation_and_zero_division_safety() -> None:
    by_category, by_subcategory = build_discount_lift_outputs(make_fact())
    tops = by_subcategory.loc[(by_subcategory["category"] == "tops") & (by_subcategory["sub_category"] == "tee")].iloc[0]
    bottoms = by_subcategory.loc[(by_subcategory["category"] == "bottoms") & (by_subcategory["sub_category"] == "jeans")].iloc[0]

    assert tops["discounted_quantity"] == 11
    assert tops["non_discounted_quantity"] == 22
    assert tops["lift_quantity_abs"] <= 0
    assert bottoms["lift_quantity_pct"] == 0.0
    assert bottoms["interpretation_label"] == "insufficient_data"


def test_price_tier_label_logic() -> None:
    assert label_price_tier(10.0, 8.0, 14.0, 12.0, 25.0) == "budget"
    assert label_price_tier(30.0, 25.0, 35.0, 12.0, 25.0) == "premium"
    assert label_price_tier(18.0, 5.0, 30.0, 12.0, 25.0) == "mixed"
