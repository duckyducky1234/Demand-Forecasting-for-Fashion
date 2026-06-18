from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.features.build_features import GROUP_COLS, build_feature_frame, load_weekly_category_demand
from src.models.registry import load_model_bundle

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_WEEKLY_MART_PATH = ROOT_DIR / "data" / "marts" / "weekly_category_demand.parquet"
DEFAULT_ARTIFACT_PATH = ROOT_DIR / "models" / "artifacts" / "category_demand_forecast_model.joblib"
DEFAULT_METADATA_PATH = ROOT_DIR / "models" / "artifacts" / "category_demand_forecast_metadata.json"


def _recent_growth_label(value: float) -> str:
    if value > 0.05:
        return "up"
    if value < -0.05:
        return "down"
    return "flat"


def _reliability_label(series_smape: float) -> str:
    if series_smape <= 0.15:
        return "high"
    if series_smape <= 0.30:
        return "medium"
    return "low"


def build_next_week_feature_frame(weekly_df: pd.DataFrame) -> pd.DataFrame:
    weekly = weekly_df.copy()
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    next_week = weekly["week_start"].max() + pd.Timedelta(days=7)

    future_rows = weekly.groupby(GROUP_COLS, as_index=False).tail(1).copy()
    future_rows["week_start"] = next_week
    for column in weekly.columns:
        if column in GROUP_COLS or column == "week_start":
            continue
        fill_value = np.nan if pd.api.types.is_numeric_dtype(weekly[column]) else pd.NA
        future_rows[column] = [fill_value] * len(future_rows)

    extended = pd.concat([weekly, future_rows], ignore_index=True, sort=False)
    features = build_feature_frame(extended)
    next_week_features = features.loc[features["week_start"] == next_week].copy()
    return next_week_features.sort_values(GROUP_COLS).reset_index(drop=True)


def create_next_week_forecast(
    model: Any,
    metadata: dict[str, Any],
    *,
    weekly_path: Path = DEFAULT_WEEKLY_MART_PATH,
) -> pd.DataFrame:
    weekly = load_weekly_category_demand(weekly_path)
    next_week_features = build_next_week_feature_frame(weekly)
    feature_columns = metadata["feature_columns"]
    
    cat_cols = [c for c in feature_columns if c in ["category", "sub_category"]]
    for c in cat_cols:
        next_week_features[c] = next_week_features[c].astype('category')
        
    predictions = model.predict(next_week_features[feature_columns])

    series_metric_map = {
        (item["category"], item["sub_category"]): item["smape"]
        for item in metadata.get("series_metrics", [])
    }

    recent_growth_base = next_week_features["recent_growth_signal_value"] / next_week_features["rolling_8_mean"].replace(0, pd.NA)
    recent_growth_base = recent_growth_base.fillna(0.0)

    result = pd.DataFrame(
        {
            "forecast_week_start": next_week_features["week_start"],
            "category": next_week_features["category"],
            "sub_category": next_week_features["sub_category"],
            "forecast_quantity": predictions,
            "model_name": metadata["selected_model_name"],
            "recent_avg_quantity": next_week_features["recent_avg_quantity"].fillna(0.0),
            "recent_growth_signal": recent_growth_base.map(_recent_growth_label),
            "reliability_label": [
                _reliability_label(series_metric_map.get((row.category, row.sub_category), 0.30))
                for row in next_week_features.itertuples(index=False)
            ],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    return result


def load_and_predict_next_week(
    artifact_path: Path = DEFAULT_ARTIFACT_PATH,
    metadata_path: Path = DEFAULT_METADATA_PATH,
    *,
    weekly_path: Path = DEFAULT_WEEKLY_MART_PATH,
) -> pd.DataFrame:
    model, metadata = load_model_bundle(artifact_path, metadata_path)
    return create_next_week_forecast(model, metadata, weekly_path=weekly_path)
