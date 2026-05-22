from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd


BASELINE_FEATURE_MAP = {
    "naive_last_week": "lag_1",
    "moving_average_4": "rolling_4_mean",
    "moving_average_8": "rolling_8_mean",
    "seasonal_naive_52": "lag_52",
}


def _fallback_prediction(frame: pd.DataFrame) -> np.ndarray:
    fallback = frame["rolling_4_mean"].copy()
    fallback = fallback.fillna(frame["lag_1"])
    fallback = fallback.fillna(frame["rolling_8_mean"])
    fallback = fallback.fillna(frame["lag_2"])
    fallback = fallback.fillna(0.0)
    return fallback.to_numpy(dtype=float)


def baseline_predict(frame: pd.DataFrame, model_name: str) -> np.ndarray:
    if model_name not in BASELINE_FEATURE_MAP:
        raise ValueError(f"Unknown baseline model: {model_name}")
    feature_name = BASELINE_FEATURE_MAP[model_name]
    prediction = pd.to_numeric(frame[feature_name], errors="coerce").copy()
    if model_name == "seasonal_naive_52":
        prediction = prediction.fillna(pd.to_numeric(frame["lag_1"], errors="coerce"))
    prediction = prediction.fillna(pd.Series(_fallback_prediction(frame), index=frame.index, dtype=float))
    return prediction.to_numpy(dtype=float)


@dataclass
class BaselineForecaster:
    model_name: str

    def fit(self, X: pd.DataFrame, y: Any | None = None) -> "BaselineForecaster":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return baseline_predict(X, self.model_name)
