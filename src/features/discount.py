from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

DEFAULT_GROUP_COLS = ["category", "sub_category"]


def add_lagged_context_features(
    df: pd.DataFrame,
    *,
    group_cols: list[str] | None = None,
    columns: Iterable[str] = (
        "avg_unit_price",
        "avg_discount",
        "discount_rate",
        "transaction_count",
        "unique_products",
        "unique_stores",
    ),
) -> pd.DataFrame:
    result = df.copy()
    group_cols = group_cols or DEFAULT_GROUP_COLS
    for column in columns:
        grouped = result.groupby(group_cols, sort=False)[column]
        result[f"{column}_lag_1"] = grouped.shift(1)
    return result
