from __future__ import annotations

import pandas as pd

from src.features.build_features import build_feature_frame
from src.models.backtest import time_based_train_test_split


def make_weekly_series() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "week_start": pd.date_range("2024-01-01", periods=8, freq="W-MON").tolist()
            + pd.date_range("2024-01-01", periods=8, freq="W-MON").tolist(),
            "category": ["tops"] * 8 + ["bottoms"] * 8,
            "sub_category": ["tee"] * 8 + ["jeans"] * 8,
            "quantity": [10, 20, 30, 40, 50, 60, 70, 80, 5, 10, 15, 20, 25, 30, 35, 40],
            "revenue": [100.0] * 16,
            "avg_unit_price": [10.0] * 16,
            "avg_discount": [0.1] * 16,
            "discount_rate": [0.1] * 16,
            "transaction_count": [5] * 16,
            "unique_products": [2] * 16,
            "unique_stores": [1] * 16,
            "gross_margin_estimate": [40.0] * 16,
        }
    )


def test_lag_features_do_not_use_current_or_future_quantity() -> None:
    features = build_feature_frame(make_weekly_series())
    row = features.loc[(features["category"] == "tops") & (features["week_start"] == pd.Timestamp("2024-01-22"))].iloc[0]
    assert row["lag_1"] == 30
    assert row["lag_2"] == 20
    assert row["lag_4"] != row["quantity"]


def test_rolling_features_use_shift_before_rolling() -> None:
    features = build_feature_frame(make_weekly_series())
    row = features.loc[(features["category"] == "tops") & (features["week_start"] == pd.Timestamp("2024-01-29"))].iloc[0]
    assert row["rolling_4_mean"] == 25
    assert row["rolling_8_mean"] == 25
    assert round(float(row["rolling_4_std"]), 6) == round(pd.Series([10, 20, 30, 40]).std(), 6)


def test_time_based_split_preserves_chronological_order() -> None:
    features = build_feature_frame(make_weekly_series())
    split = time_based_train_test_split(features, date_col="week_start", train_ratio=0.75)
    assert split.train_df["week_start"].max() < split.test_df["week_start"].min()
    assert split.train_df["week_start"].nunique() == 6
    assert split.test_df["week_start"].nunique() == 2
