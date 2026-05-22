from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.features.calendar import add_calendar_features
from src.features.demand import add_lag_features, add_rolling_demand_features
from src.features.discount import add_lagged_context_features

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_WEEKLY_MART_PATH = ROOT_DIR / "data" / "marts" / "weekly_category_demand.parquet"
DEFAULT_FEATURE_OUTPUT_PATH = ROOT_DIR / "data" / "marts" / "forecast_features_category_weekly.parquet"

GROUP_COLS = ["category", "sub_category"]
REQUIRED_COLUMNS = [
    "week_start",
    "category",
    "sub_category",
    "quantity",
    "revenue",
    "avg_unit_price",
    "avg_discount",
    "discount_rate",
    "transaction_count",
    "unique_products",
    "unique_stores",
    "gross_margin_estimate",
]


def load_weekly_category_demand(path: Path = DEFAULT_WEEKLY_MART_PATH) -> pd.DataFrame:
    df = pd.read_parquet(path)
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"weekly mart is missing required columns: {missing}")
    df = df[REQUIRED_COLUMNS].copy()
    df["week_start"] = pd.to_datetime(df["week_start"])
    df["category"] = df["category"].astype("string")
    df["sub_category"] = df["sub_category"].astype("string")
    return df.sort_values(GROUP_COLS + ["week_start"]).reset_index(drop=True)


def build_feature_frame(weekly_df: pd.DataFrame) -> pd.DataFrame:
    features = weekly_df.sort_values(GROUP_COLS + ["week_start"]).reset_index(drop=True).copy()
    features = add_calendar_features(features, date_col="week_start")
    features = add_lag_features(features, group_cols=GROUP_COLS, target_col="quantity", lags=(1, 2, 4, 8, 52))
    features = add_rolling_demand_features(features, group_cols=GROUP_COLS, target_col="quantity")
    features = add_lagged_context_features(features, group_cols=GROUP_COLS)
    features["recent_avg_quantity"] = features["rolling_4_mean"]
    features["recent_growth_signal_value"] = features["rolling_4_mean"] - features["rolling_8_mean"]
    return features


def build_and_save_features(
    weekly_path: Path = DEFAULT_WEEKLY_MART_PATH,
    output_path: Path = DEFAULT_FEATURE_OUTPUT_PATH,
) -> dict[str, Any]:
    weekly_df = load_weekly_category_demand(weekly_path)
    features = build_feature_frame(weekly_df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    features.to_parquet(output_path, index=False)
    return {
        "output_path": str(output_path),
        "shape": [int(features.shape[0]), int(features.shape[1])],
        "date_range": {
            "min_week_start": features["week_start"].min().date().isoformat(),
            "max_week_start": features["week_start"].max().date().isoformat(),
        },
        "series_count": int(features[GROUP_COLS].drop_duplicates().shape[0]),
    }


def main() -> None:
    print(json.dumps(build_and_save_features(), indent=2))


if __name__ == "__main__":
    main()
