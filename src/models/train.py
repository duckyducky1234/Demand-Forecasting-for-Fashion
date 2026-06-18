from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import lightgbm as lgb
from src.models.optuna_tuner import tune_lgbm_hyperparameters

from src.features.build_features import (
    DEFAULT_FEATURE_OUTPUT_PATH,
    DEFAULT_WEEKLY_MART_PATH,
    GROUP_COLS,
    build_and_save_features,
)
from src.models.backtest import time_based_train_test_split
from src.models.baselines import BaselineForecaster, baseline_predict
from src.models.metrics import metric_bundle
from src.models.predict import create_next_week_forecast
from src.models.registry import save_model_bundle

ROOT_DIR = Path(__file__).resolve().parents[2]
REPORTS_METRICS_DIR = ROOT_DIR / "reports" / "metrics"
REPORTS_TABLES_DIR = ROOT_DIR / "reports" / "tables"
MODELS_ARTIFACTS_DIR = ROOT_DIR / "models" / "artifacts"

TARGET_COL = "quantity"
DATE_COL = "week_start"
CATEGORICAL_FEATURES = ["category", "sub_category"]
NUMERIC_FEATURES = [
    "year",
    "month",
    "quarter",
    "week_of_year",
    "week_index",
    "lag_1",
    "lag_2",
    "lag_4",
    "lag_8",
    "lag_52",
    "rolling_4_mean",
    "rolling_8_mean",
    "rolling_4_std",
    "rolling_12_mean",
    "avg_unit_price_lag_1",
    "avg_discount_lag_1",
    "discount_rate_lag_1",
    "transaction_count_lag_1",
    "unique_products_lag_1",
    "unique_stores_lag_1",
]
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
BASELINE_MODEL_NAMES = ["naive_last_week", "moving_average_4", "moving_average_8", "seasonal_naive_52"]


def load_feature_table(path: Path = DEFAULT_FEATURE_OUTPUT_PATH) -> pd.DataFrame:
    if not path.exists():
        build_and_save_features(output_path=path)
    features = pd.read_parquet(path)
    features[DATE_COL] = pd.to_datetime(features[DATE_COL])
    features["category"] = features["category"].astype("string")
    features["sub_category"] = features["sub_category"].astype("string")
    return features.sort_values(GROUP_COLS + [DATE_COL]).reset_index(drop=True)


def build_lgbm_model(best_params: dict[str, Any] | None = None) -> lgb.LGBMRegressor:
    if best_params is None:
        best_params = {
            "objective": "regression",
            "metric": "mape",
            "boosting_type": "gbdt",
            "random_state": 42,
            "verbosity": -1,
        }
    return lgb.LGBMRegressor(**best_params)


def evaluate_baselines(train_df: pd.DataFrame, test_df: pd.DataFrame) -> tuple[dict[str, Any], dict[str, pd.DataFrame]]:
    y_train = train_df[TARGET_COL].to_numpy()
    summary: dict[str, Any] = {}
    prediction_frames: dict[str, pd.DataFrame] = {}

    for model_name in BASELINE_MODEL_NAMES:
        preds = baseline_predict(test_df, model_name)
        metrics = metric_bundle(test_df[TARGET_COL].to_numpy(), preds, y_train=y_train, seasonality=1)
        frame = _prediction_frame(test_df, preds, model_name, split_flag="test")
        prediction_frames[model_name] = frame
        summary[model_name] = {
            "overall_metrics": metrics,
            "series_metrics": _series_metric_records(frame, train_df),
        }
    return summary, prediction_frames


def evaluate_ml_model(features: pd.DataFrame, train_df: pd.DataFrame, test_df: pd.DataFrame) -> tuple[lgb.LGBMRegressor, dict[str, Any], pd.DataFrame]:
    print("Tuning LightGBM hyperparameters with Optuna...")
    best_params = tune_lgbm_hyperparameters(
        features=features, 
        feature_cols=FEATURE_COLUMNS, 
        target_col=TARGET_COL, 
        date_col=DATE_COL,
        n_trials=10,
    )
    print(f"Best params found: {best_params}")
    model = build_lgbm_model(best_params)
    
    train_df_lgb = train_df.copy()
    test_df_lgb = test_df.copy()
    cat_cols = [c for c in FEATURE_COLUMNS if c in CATEGORICAL_FEATURES]
    for c in cat_cols:
        train_df_lgb[c] = train_df_lgb[c].astype('category')
        test_df_lgb[c] = test_df_lgb[c].astype('category')
        
    model.fit(train_df_lgb[FEATURE_COLUMNS], train_df_lgb[TARGET_COL], categorical_feature=cat_cols)
    preds = model.predict(test_df_lgb[FEATURE_COLUMNS])
    
    metrics = metric_bundle(test_df_lgb[TARGET_COL].to_numpy(), preds, y_train=train_df_lgb[TARGET_COL].to_numpy(), seasonality=1)
    frame = _prediction_frame(test_df_lgb, preds, "lightgbm_optuna", split_flag="test")
    result = {
        "lightgbm_optuna": {
            "overall_metrics": metrics,
            "series_metrics": _series_metric_records(frame, train_df_lgb),
        }
    }
    return model, result, frame


def _prediction_frame(test_df: pd.DataFrame, preds: np.ndarray, model_name: str, *, split_flag: str) -> pd.DataFrame:
    frame = test_df[[DATE_COL, "category", "sub_category", TARGET_COL, "revenue"]].copy()
    frame = frame.rename(columns={TARGET_COL: "actual_quantity"})
    frame["forecast_quantity"] = preds
    frame["absolute_error"] = (frame["actual_quantity"] - frame["forecast_quantity"]).abs()
    denominator = frame["actual_quantity"].replace(0, np.nan)
    frame["percentage_error"] = ((frame["forecast_quantity"] - frame["actual_quantity"]) / denominator).fillna(0.0)
    frame["model_name"] = model_name
    frame["split_flag"] = split_flag
    return frame


def _series_metric_records(prediction_frame: pd.DataFrame, train_df: pd.DataFrame) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for (category, sub_category), group in prediction_frame.groupby(["category", "sub_category"], dropna=False):
        train_series = train_df.loc[
            (train_df["category"] == category) & (train_df["sub_category"] == sub_category),
            TARGET_COL,
        ].to_numpy()
        metrics = metric_bundle(
            group["actual_quantity"].to_numpy(),
            group["forecast_quantity"].to_numpy(),
            y_train=train_series,
            seasonality=1,
        )
        records.append(
            {
                "category": category,
                "sub_category": sub_category,
                **metrics,
            }
        )
    return sorted(records, key=lambda item: item["smape"])


def select_best_model(baseline_summary: dict[str, Any], ml_summary: dict[str, Any]) -> dict[str, Any]:
    baseline_scores = [
        (name, values["overall_metrics"]["smape"], values["overall_metrics"]["mase"])
        for name, values in baseline_summary.items()
    ]
    best_baseline_name, best_baseline_smape, best_baseline_mase = min(baseline_scores, key=lambda item: (item[1], item[2]))
    ml_name = next(iter(ml_summary))
    ml_metrics = ml_summary[ml_name]["overall_metrics"]

    clearly_better = (
        ml_metrics["smape"] <= best_baseline_smape * 0.99
        and ml_metrics["mase"] <= best_baseline_mase
        and ml_metrics["wape"] <= baseline_summary[best_baseline_name]["overall_metrics"]["wape"]
    )
    if clearly_better:
        return {
            "selected_model_name": ml_name,
            "selected_model_type": "ml",
            "reason": (
                f"{ml_name} beat the best baseline ({best_baseline_name}) on sMAPE, MASE, and WAPE "
                "with at least 1% sMAPE improvement."
            ),
        }
    return {
        "selected_model_name": best_baseline_name,
        "selected_model_type": "baseline",
        "reason": (
            f"Selected {best_baseline_name} because the ML model did not clearly beat the best baseline "
            "under the M6 selection rule."
        ),
    }


def build_business_summary_markdown(
    *,
    selection: dict[str, Any],
    selected_metrics: dict[str, Any],
    prediction_frame: pd.DataFrame,
) -> str:
    by_series = (
        prediction_frame.groupby(["category", "sub_category"], dropna=False)
        .agg(
            mae=("absolute_error", "mean"),
            smape=("percentage_error", lambda s: float(np.mean(np.abs(s)))),
            bias=("forecast_quantity", lambda s: 0.0),
            actual_quantity=("actual_quantity", "sum"),
            forecast_quantity=("forecast_quantity", "sum"),
        )
        .reset_index()
    )
    by_series["bias"] = by_series["forecast_quantity"] - by_series["actual_quantity"]
    best = by_series.sort_values("mae").head(5)
    worst = by_series.sort_values("mae", ascending=False).head(5)
    overall_bias = selected_metrics["overall_metrics"]["bias"]
    bias_message_en = "underforecast risk" if overall_bias < 0 else "overforecast risk"

    def _series_lines(df: pd.DataFrame) -> str:
        return "\n".join(
            f"- {row.category} | {row.sub_category}: MAE {row.mae:,.2f}, total actual {row.actual_quantity:,.0f}, total forecast {row.forecast_quantity:,.0f}"
            for row in df.itertuples(index=False)
        )

    return f"""# Forecast Business Summary

The selected M6 model is `{selection['selected_model_name']}` and its type is `{selection['selected_model_type']}`. Selection reason: {selection['reason']}

Test summary:
- sMAPE: {selected_metrics['overall_metrics']['smape']:.4f}
- WAPE: {selected_metrics['overall_metrics']['wape']:.4f}
- MASE: {selected_metrics['overall_metrics']['mase']:.4f}
- Bias: {selected_metrics['overall_metrics']['bias']:.2f} ({bias_message_en})

Best-performing category/subcategory series:
{_series_lines(best)}

Worst-performing category/subcategory series:
{_series_lines(worst)}

Limitation: this forecast is weekly demand at category/subcategory level, not an exact stock recommendation. Negative `line_total` transactions were excluded from demand forecasting because they likely represent returns, refunds, or accounting corrections.
"""


def _write_json(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def run_training_pipeline(
    weekly_path: Path = DEFAULT_WEEKLY_MART_PATH,
    feature_output_path: Path = DEFAULT_FEATURE_OUTPUT_PATH,
) -> dict[str, Any]:
    feature_info = build_and_save_features(weekly_path=weekly_path, output_path=feature_output_path)
    features = load_feature_table(feature_output_path)
    split = time_based_train_test_split(features, date_col=DATE_COL, train_ratio=0.8)
    train_df = split.train_df
    test_df = split.test_df

    baseline_summary, baseline_prediction_frames = evaluate_baselines(train_df, test_df)
    ml_pipeline, ml_summary, ml_prediction_frame = evaluate_ml_model(features, train_df, test_df)
    selection = select_best_model(baseline_summary, ml_summary)

    if selection["selected_model_type"] == "ml":
        selected_model = build_lgbm_model(ml_pipeline.get_params())
        features_lgb = features.copy()
        cat_cols = [c for c in FEATURE_COLUMNS if c in CATEGORICAL_FEATURES]
        for c in cat_cols:
            features_lgb[c] = features_lgb[c].astype('category')
        selected_model.fit(features_lgb[FEATURE_COLUMNS], features_lgb[TARGET_COL], categorical_feature=cat_cols)
        selected_metrics = ml_summary["lightgbm_optuna"]
        selected_prediction_frame = ml_prediction_frame
    else:
        selected_model = BaselineForecaster(selection["selected_model_name"]).fit(features[FEATURE_COLUMNS], features[TARGET_COL])
        selected_metrics = baseline_summary[selection["selected_model_name"]]
        selected_prediction_frame = baseline_prediction_frames[selection["selected_model_name"]]

    artifact_path = MODELS_ARTIFACTS_DIR / "category_demand_forecast_model.joblib"
    metadata_path = MODELS_ARTIFACTS_DIR / "category_demand_forecast_metadata.json"
    baseline_metrics_path = REPORTS_METRICS_DIR / "baseline_metrics.json"
    model_metrics_path = REPORTS_METRICS_DIR / "model_metrics.json"
    forecast_vs_actual_path = REPORTS_TABLES_DIR / "forecast_vs_actual_category_weekly.csv"
    next_week_forecast_path = REPORTS_TABLES_DIR / "next_week_forecast_category_weekly.csv"
    model_selection_path = REPORTS_TABLES_DIR / "forecast_model_selection.md"
    business_summary_path = REPORTS_TABLES_DIR / "forecast_business_summary.md"

    metadata = {
        "selected_model_name": selection["selected_model_name"],
        "selected_model_type": selection["selected_model_type"],
        "selection_reason": selection["reason"],
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET_COL,
        "date_column": DATE_COL,
        "train_week_start_min": train_df[DATE_COL].min().date().isoformat(),
        "train_week_start_max": train_df[DATE_COL].max().date().isoformat(),
        "test_week_start_min": test_df[DATE_COL].min().date().isoformat(),
        "test_week_start_max": test_df[DATE_COL].max().date().isoformat(),
        "feature_table_path": str(feature_output_path),
        "feature_table_shape": [int(features.shape[0]), int(features.shape[1])],
        "overall_metrics": selected_metrics["overall_metrics"],
        "series_metrics": selected_metrics["series_metrics"],
    }

    save_model_bundle(selected_model, metadata, artifact_path=artifact_path, metadata_path=metadata_path)
    _write_json(baseline_summary, baseline_metrics_path)
    _write_json(ml_summary, model_metrics_path)

    selected_prediction_frame.to_csv(forecast_vs_actual_path, index=False)
    next_week_forecast = create_next_week_forecast(selected_model, metadata, weekly_path=weekly_path)
    next_week_forecast.to_csv(next_week_forecast_path, index=False)

    model_selection_path.parent.mkdir(parents=True, exist_ok=True)
    model_selection_path.write_text(
        "\n".join(
            [
                "# Forecast Model Selection",
                f"- Selected model: `{selection['selected_model_name']}`",
                f"- Model type: `{selection['selected_model_type']}`",
                f"- Reason: {selection['reason']}",
                f"- Test sMAPE: {selected_metrics['overall_metrics']['smape']:.4f}",
                f"- Test WAPE: {selected_metrics['overall_metrics']['wape']:.4f}",
                f"- Test MASE: {selected_metrics['overall_metrics']['mase']:.4f}",
            ]
        ),
        encoding="utf-8",
    )

    business_summary_path.write_text(
        build_business_summary_markdown(
            selection=selection,
            selected_metrics=selected_metrics,
            prediction_frame=selected_prediction_frame,
        ),
        encoding="utf-8",
    )

    return {
        "feature_info": feature_info,
        "baseline_metrics_path": str(baseline_metrics_path),
        "model_metrics_path": str(model_metrics_path),
        "forecast_vs_actual_path": str(forecast_vs_actual_path),
        "next_week_forecast_path": str(next_week_forecast_path),
        "model_selection_path": str(model_selection_path),
        "business_summary_path": str(business_summary_path),
        "artifact_path": str(artifact_path),
        "metadata_path": str(metadata_path),
        "selected_model_name": selection["selected_model_name"],
        "selected_model_type": selection["selected_model_type"],
        "selected_model_reason": selection["reason"],
        "selected_metrics": selected_metrics["overall_metrics"],
    }


def main() -> None:
    print(json.dumps(run_training_pipeline(), indent=2))


if __name__ == "__main__":
    main()
