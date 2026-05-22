from __future__ import annotations

import pandas as pd

from src.models.baselines import BaselineForecaster, baseline_predict
from src.models.train import select_best_model


def make_feature_rows() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "lag_1": [10.0, 20.0],
            "lag_2": [9.0, 18.0],
            "lag_4": [8.0, 16.0],
            "lag_52": [7.0, None],
            "rolling_4_mean": [9.5, 19.5],
            "rolling_8_mean": [9.0, 18.0],
        }
    )


def test_baseline_models_generate_forecasts() -> None:
    frame = make_feature_rows()
    assert list(baseline_predict(frame, "naive_last_week")) == [10.0, 20.0]
    assert list(baseline_predict(frame, "moving_average_4")) == [9.5, 19.5]
    assert list(baseline_predict(frame, "moving_average_8")) == [9.0, 18.0]
    assert list(baseline_predict(frame, "seasonal_naive_52")) == [7.0, 20.0]


def test_baseline_forecaster_wrapper_predicts() -> None:
    model = BaselineForecaster("naive_last_week").fit(make_feature_rows())
    preds = model.predict(make_feature_rows())
    assert len(preds) == 2


def test_model_selection_picks_baseline_if_ml_underperforms() -> None:
    baseline_summary = {
        "naive_last_week": {"overall_metrics": {"smape": 0.20, "mase": 0.90, "wape": 0.18}},
        "moving_average_4": {"overall_metrics": {"smape": 0.18, "mase": 0.85, "wape": 0.16}},
    }
    ml_summary = {
        "hist_gradient_boosting": {"overall_metrics": {"smape": 0.179, "mase": 0.86, "wape": 0.17}}
    }
    selection = select_best_model(baseline_summary, ml_summary)
    assert selection["selected_model_name"] == "moving_average_4"
    assert selection["selected_model_type"] == "baseline"
