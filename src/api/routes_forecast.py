from __future__ import annotations

from fastapi import APIRouter, Query

from src.api.dependencies import (
    ArtifactMissingError,
    MODELS_ARTIFACTS_DIR,
    REPORTS_METRICS_DIR,
    REPORTS_TABLES_DIR,
    build_error_response,
    build_success_response,
    dataframe_to_records,
    filter_by_category,
    filter_by_date,
    limit_records,
    safe_read_csv,
    safe_read_json,
)

router = APIRouter(prefix="/api/forecast", tags=["forecast"])


@router.get("/summary")
def get_forecast_summary():
    try:
        baseline_metrics = safe_read_json(str(REPORTS_METRICS_DIR / "baseline_metrics.json"))
        model_metrics = safe_read_json(str(REPORTS_METRICS_DIR / "model_metrics.json"))
        metadata = safe_read_json(str(MODELS_ARTIFACTS_DIR / "category_demand_forecast_metadata.json"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    data = {
        "selected_model": metadata.get("selected_model_name"),
        "selected_model_type": metadata.get("selected_model_type"),
        "selected_model_reason": metadata.get("selection_reason"),
        "baseline_metrics": baseline_metrics,
        "ml_metrics": model_metrics,
        "test_period": {
            "start_date": metadata.get("test_week_start_min"),
            "end_date": metadata.get("test_week_start_max"),
        },
        "scope_limitation": "Weekly category/subcategory demand only, not exact SKU-level stock recommendation.",
    }
    return build_success_response(
        data=data,
        source="baseline_metrics.json, model_metrics.json, category_demand_forecast_metadata.json",
    )


@router.get("/next-week")
def get_next_week_forecast(
    category: str | None = None,
    sub_category: str | None = None,
    limit: int | None = Query(None, ge=1),
):
    try:
        forecast = safe_read_csv(str(REPORTS_TABLES_DIR / "next_week_forecast_category_weekly.csv"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    forecast = filter_by_category(forecast, category=category, sub_category=sub_category)
    forecast = forecast.sort_values(["forecast_quantity"], ascending=[False])
    forecast = limit_records(forecast, limit)
    return build_success_response(
        data={"records": dataframe_to_records(forecast), "count": int(len(forecast))},
        source="next_week_forecast_category_weekly.csv",
    )


@router.get("/backtest")
def get_forecast_backtest(
    category: str | None = None,
    sub_category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int | None = Query(None, ge=1),
):
    try:
        backtest = safe_read_csv(str(REPORTS_TABLES_DIR / "forecast_vs_actual_category_weekly.csv"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    backtest = filter_by_category(backtest, category=category, sub_category=sub_category)
    backtest = filter_by_date(backtest, date_col="week_start", start_date=start_date, end_date=end_date)
    backtest = backtest.sort_values(["week_start", "category", "sub_category"])
    backtest = limit_records(backtest, limit)
    return build_success_response(
        data={"records": dataframe_to_records(backtest), "count": int(len(backtest))},
        source="forecast_vs_actual_category_weekly.csv",
    )
