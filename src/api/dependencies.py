from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi.responses import JSONResponse

ROOT_DIR = Path(__file__).resolve().parents[2]
MARTS_DIR = ROOT_DIR / "data" / "marts"
REPORTS_TABLES_DIR = ROOT_DIR / "reports" / "tables"
REPORTS_METRICS_DIR = ROOT_DIR / "reports" / "metrics"
MODELS_ARTIFACTS_DIR = ROOT_DIR / "models" / "artifacts"

FORBIDDEN_PII_KEYS = {"name", "email", "telephone", "date_of_birth"}


class ArtifactMissingError(FileNotFoundError):
    def __init__(self, source: str, hint: str) -> None:
        self.source = source
        self.hint = hint
        super().__init__(hint)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def artifact_exists(path: Path) -> bool:
    return path.exists()


def _raise_missing(path: Path) -> None:
    raise ArtifactMissingError(
        source=str(path),
        hint=f"Required artifact is missing. Please run the upstream pipeline that generates `{path.name}`.",
    )


def clear_caches() -> None:
    safe_read_csv.cache_clear()
    safe_read_json.cache_clear()
    safe_read_parquet.cache_clear()


@lru_cache(maxsize=64)
def safe_read_csv(path_str: str) -> pd.DataFrame:
    path = Path(path_str)
    if not artifact_exists(path):
        _raise_missing(path)
    return pd.read_csv(path)


@lru_cache(maxsize=64)
def safe_read_json(path_str: str) -> dict[str, Any]:
    path = Path(path_str)
    if not artifact_exists(path):
        _raise_missing(path)
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=64)
def safe_read_parquet(path_str: str) -> pd.DataFrame:
    path = Path(path_str)
    if not artifact_exists(path):
        _raise_missing(path)
    return pd.read_parquet(path)


def ensure_no_pii(df: pd.DataFrame) -> None:
    found = sorted(FORBIDDEN_PII_KEYS.intersection(df.columns))
    if found:
        raise ValueError(f"PII keys are not allowed in API responses: {found}")


def to_jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_jsonable(item) for item in value]
    if isinstance(value, tuple):
        return [to_jsonable(item) for item in value]
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, pd.DataFrame):
        return dataframe_to_records(value)
    if isinstance(value, pd.Series):
        return [to_jsonable(item) for item in value.tolist()]
    if value is pd.NA or (isinstance(value, float) and pd.isna(value)):
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return value
    return value


def dataframe_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    ensure_no_pii(df)
    return [to_jsonable(record) for record in df.to_dict(orient="records")]


def build_success_response(*, data: Any, source: str, language: str = "en") -> dict[str, Any]:
    return {
        "status": "success",
        "language": "en",
        "generated_at": utc_now_iso(),
        "source": source,
        "data": to_jsonable(data),
    }


def build_error_response(*, source: str, message: str, status_code: int = 503) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "error",
            "message": message,
            "source": source,
        },
    )


def filter_by_date(
    df: pd.DataFrame,
    *,
    date_col: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    result = df.copy()
    result[date_col] = pd.to_datetime(result[date_col])
    if start_date:
        result = result.loc[result[date_col] >= pd.Timestamp(start_date)]
    if end_date:
        result = result.loc[result[date_col] <= pd.Timestamp(end_date)]
    return result


def filter_by_category(
    df: pd.DataFrame,
    *,
    category: str | None = None,
    sub_category: str | None = None,
) -> pd.DataFrame:
    result = df.copy()
    if category:
        result = result.loc[result["category"].astype(str).str.casefold() == category.casefold()]
    if sub_category and "sub_category" in result.columns:
        result = result.loc[result["sub_category"].astype(str).str.casefold() == sub_category.casefold()]
    return result


def limit_records(df: pd.DataFrame, limit: int | None = None) -> pd.DataFrame:
    if limit is None or limit <= 0:
        return df
    return df.head(limit).copy()


def get_artifact_paths() -> dict[str, Path]:
    return {
        "dashboard_kpis": MARTS_DIR / "dashboard_kpis.parquet",
        "weekly_category_demand": MARTS_DIR / "weekly_category_demand.parquet",
        "monthly_category_demand": MARTS_DIR / "monthly_category_demand.parquet",
        "category_growth": REPORTS_TABLES_DIR / "category_growth.csv",
        "discount_lift_by_category": REPORTS_TABLES_DIR / "discount_lift_by_category.csv",
        "discount_lift_by_subcategory": REPORTS_TABLES_DIR / "discount_lift_by_subcategory.csv",
        "price_summary_by_category": REPORTS_TABLES_DIR / "price_summary_by_category.csv",
        "price_summary_by_subcategory": REPORTS_TABLES_DIR / "price_summary_by_subcategory.csv",
        "demand_attention_list": REPORTS_TABLES_DIR / "demand_attention_list.csv",
        "forecast_vs_actual": REPORTS_TABLES_DIR / "forecast_vs_actual_category_weekly.csv",
        "next_week_forecast": REPORTS_TABLES_DIR / "next_week_forecast_category_weekly.csv",
        "business_insights": REPORTS_TABLES_DIR / "business_insights.json",
        "eda_summary": REPORTS_TABLES_DIR / "eda_summary.json",
        "baseline_metrics": REPORTS_METRICS_DIR / "baseline_metrics.json",
        "model_metrics": REPORTS_METRICS_DIR / "model_metrics.json",
        "forecast_metadata": MODELS_ARTIFACTS_DIR / "category_demand_forecast_metadata.json",
    }


def artifact_availability_summary() -> dict[str, bool]:
    return {name: artifact_exists(path) for name, path in get_artifact_paths().items()}
