from __future__ import annotations

import pandas as pd

from src.analytics.product_insights import (
    build_category_growth,
    build_category_growth_for_complete_periods,
    build_demand_attention_list,
    compute_attention_score,
    determine_trend_label,
    latest_complete_periods,
)


def make_weekly() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "week_start": pd.date_range("2024-01-01", periods=4, freq="W-MON").tolist()
            + pd.date_range("2024-01-01", periods=4, freq="W-MON").tolist(),
            "category": ["tops"] * 4 + ["bottoms"] * 4,
            "sub_category": ["tee"] * 4 + ["jeans"] * 4,
            "quantity": [100, 110, 121, 145, 80, 40, 120, 30],
            "revenue": [1000, 1100, 1210, 1450, 800, 400, 1200, 300],
            "avg_unit_price": [10.0] * 8,
            "avg_discount": [0.1] * 8,
            "discount_rate": [0.1] * 8,
            "transaction_count": [10] * 8,
            "unique_stores": [2] * 8,
            "unique_products": [3] * 8,
            "gross_margin_estimate": [500.0] * 8,
        }
    )


def make_monthly() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "month_start": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-01-01", "2024-02-01"]),
            "category": ["tops", "tops", "bottoms", "bottoms"],
            "sub_category": ["tee", "tee", "jeans", "jeans"],
            "quantity": [200, 260, 150, 120],
            "revenue": [2000.0, 2600.0, 1500.0, 1200.0],
            "avg_unit_price": [10.0] * 4,
            "avg_discount": [0.1] * 4,
            "discount_rate": [0.1] * 4,
            "transaction_count": [20] * 4,
            "unique_stores": [2] * 4,
            "unique_products": [3] * 4,
            "gross_margin_estimate": [1000.0] * 4,
        }
    )


def test_growth_calculation_and_labels() -> None:
    growth = build_category_growth(make_weekly(), make_monthly())
    tops = growth.loc[(growth["category"] == "tops") & (growth["sub_category"] == "tee")].iloc[0]
    bottoms = growth.loc[(growth["category"] == "bottoms") & (growth["sub_category"] == "jeans")].iloc[0]

    assert round(float(tops["wow_quantity_growth_pct"]), 6) == round((145 - 121) / 121, 6)
    assert round(float(tops["mom_quantity_growth_pct"]), 6) == round((260 - 200) / 200, 6)
    assert tops["trend_label"] in {"fast_growing", "growing"}
    assert bottoms["trend_label"] in {"volatile", "declining"}


def test_trend_label_logic_handles_stable_and_insufficient() -> None:
    assert determine_trend_label(0.01, -0.02, [100, 101, 99, 100, 100]) == "stable"
    assert determine_trend_label(None, 0.1, [1, 2, 3]) == "insufficient_data"


def test_attention_score_logic() -> None:
    score, label = compute_attention_score(
        forecast_quantity=180,
        recent_avg_quantity=100,
        recent_growth_signal="up",
        reliability_label="high",
        trend_label="fast_growing",
    )
    assert score >= 60
    assert label == "high_priority"


def test_build_demand_attention_list() -> None:
    growth = build_category_growth(make_weekly(), make_monthly())
    next_week = pd.DataFrame(
        {
            "forecast_week_start": ["2024-02-05", "2024-02-05"],
            "category": ["tops", "bottoms"],
            "sub_category": ["tee", "jeans"],
            "forecast_quantity": [160.0, 35.0],
            "model_name": ["seasonal_naive_52", "seasonal_naive_52"],
            "recent_avg_quantity": [119.0, 67.5],
            "recent_growth_signal": ["up", "down"],
            "reliability_label": ["high", "medium"],
            "generated_at": ["2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"],
        }
    )
    attention = build_demand_attention_list(next_week, growth)
    assert set(["attention_score", "attention_label", "suggested_action"]) <= set(attention.columns)
    assert not any(column.endswith("_vi") for column in attention.columns)


def test_complete_period_growth_uses_previous_full_week_and_month() -> None:
    latest_week_start, latest_month_start = latest_complete_periods(pd.Timestamp("2025-03-18"))
    assert latest_week_start == pd.Timestamp("2025-03-10")
    assert latest_month_start == pd.Timestamp("2025-02-01")

    growth = build_category_growth_for_complete_periods(
        make_weekly(),
        make_monthly(),
        max_observed_date=pd.Timestamp("2024-02-20"),
    )
    assert not growth.empty
