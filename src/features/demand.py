from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

DEFAULT_GROUP_COLS = ["category", "sub_category"]


def add_lag_features(
    df: pd.DataFrame,
    *,
    group_cols: list[str] | None = None,
    target_col: str = "quantity",
    lags: Iterable[int] = (1, 2, 4, 8, 52),
) -> pd.DataFrame:
    result = df.copy()
    group_cols = group_cols or DEFAULT_GROUP_COLS
    grouped = result.groupby(group_cols, sort=False)[target_col]
    for lag in lags:
        result[f"lag_{lag}"] = grouped.shift(lag)
    return result


def add_rolling_demand_features(
    df: pd.DataFrame,
    *,
    group_cols: list[str] | None = None,
    target_col: str = "quantity",
) -> pd.DataFrame:
    result = df.copy()
    group_cols = group_cols or DEFAULT_GROUP_COLS
    grouped = result.groupby(group_cols, sort=False)[target_col]

    result["rolling_4_mean"] = grouped.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    result["rolling_8_mean"] = grouped.transform(lambda s: s.shift(1).rolling(8, min_periods=1).mean())
    result["rolling_4_std"] = grouped.transform(lambda s: s.shift(1).rolling(4, min_periods=2).std())
    result["rolling_12_mean"] = grouped.transform(lambda s: s.shift(1).rolling(12, min_periods=1).mean())
    return result
