from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import pandas as pd

from src.api.dependencies import (
    MODELS_ARTIFACTS_DIR,
    REPORTS_METRICS_DIR,
    REPORTS_TABLES_DIR,
    dataframe_to_records,
    filter_by_category,
    limit_records,
    safe_read_csv,
    safe_read_json,
    to_jsonable,
)
from src.chatbot.safety import sanitize_payload

DEFAULT_LIMIT = 5


@dataclass(frozen=True)
class ToolResult:
    name: str
    source: str
    data: dict[str, Any]
    warnings: list[str]

    def to_context(self) -> dict[str, Any]:
        return sanitize_payload(
            {
                "tool": self.name,
                "source": self.source,
                "data": self.data,
                "warnings": self.warnings,
            }
        )


def _records(df: pd.DataFrame, *, limit: int = DEFAULT_LIMIT) -> list[dict[str, Any]]:
    return dataframe_to_records(limit_records(df, limit))


def _business_insights_path():
    return REPORTS_TABLES_DIR / "business_insights.json"


def _english_summary(payload: dict[str, Any]) -> dict[str, Any]:
    return payload.get("summary", payload.get("en", {}))


def _english_attention_columns(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    if "suggested_action" not in result.columns and "suggested_action_en" in result.columns:
        result["suggested_action"] = result["suggested_action_en"]
    return result.drop(columns=[column for column in ("suggested_action_en",) if column in result.columns])


def get_kpis(*, language: str = "en", limit: int = DEFAULT_LIMIT, **_: Any) -> ToolResult:
    insights = safe_read_json(str(_business_insights_path()))
    overview = insights.get("metadata", {}).get("dataset_overview", {})
    data = {
        "total_revenue": overview.get("total_revenue"),
        "total_quantity": overview.get("total_quantity_sold"),
        "total_orders": overview.get("total_orders_transactions"),
        "average_order_value": overview.get("avg_order_value"),
        "discount_rate": overview.get("overall_discount_rate"),
        "gross_margin_estimate": overview.get("gross_margin_estimate"),
        "top_category": overview.get("top_category"),
        "top_subcategory": overview.get("top_subcategory"),
        "date_range": overview.get("date_range"),
        "number_of_categories": overview.get("number_of_categories"),
        "number_of_subcategories": overview.get("number_of_subcategories"),
    }
    return ToolResult(
        name="get_kpis",
        source=_business_insights_path().name,
        data=to_jsonable(data),
        warnings=[],
    )


def get_category_growth(
    *,
    language: str = "en",
    category: str | None = None,
    sub_category: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> ToolResult:
    growth = safe_read_csv(str(REPORTS_TABLES_DIR / "category_growth.csv"))
    growth = filter_by_category(growth, category=category, sub_category=sub_category)
    growth = growth.sort_values("wow_quantity_growth_pct", ascending=False)
    return ToolResult(
        name="get_category_growth",
        source="category_growth.csv",
        data={"records": _records(growth, limit=limit), "count": int(len(growth))},
        warnings=[],
    )


def get_discount_lift(
    *,
    language: str = "en",
    category: str | None = None,
    sub_category: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> ToolResult:
    category_df = safe_read_csv(str(REPORTS_TABLES_DIR / "discount_lift_by_category.csv"))
    subcategory_df = safe_read_csv(str(REPORTS_TABLES_DIR / "discount_lift_by_subcategory.csv"))
    df = subcategory_df if category or sub_category else category_df
    df = filter_by_category(df, category=category, sub_category=sub_category)
    df = df.sort_values("lift_quantity_pct", ascending=False)
    return ToolResult(
        name="get_discount_lift",
        source="discount_lift_by_category.csv, discount_lift_by_subcategory.csv",
        data={"records": _records(df, limit=limit), "count": int(len(df))},
        warnings=["Discount lift is descriptive association, not causal proof."],
    )


def get_price_summary(
    *,
    language: str = "en",
    category: str | None = None,
    sub_category: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> ToolResult:
    category_df = safe_read_csv(str(REPORTS_TABLES_DIR / "price_summary_by_category.csv"))
    subcategory_df = safe_read_csv(str(REPORTS_TABLES_DIR / "price_summary_by_subcategory.csv"))
    df = subcategory_df if category or sub_category else category_df
    df = filter_by_category(df, category=category, sub_category=sub_category)
    df = df.sort_values("revenue", ascending=False)
    return ToolResult(
        name="get_price_summary",
        source="price_summary_by_category.csv, price_summary_by_subcategory.csv",
        data={"records": _records(df, limit=limit), "count": int(len(df))},
        warnings=[],
    )


def get_forecast_summary(*, language: str = "en", limit: int = DEFAULT_LIMIT, **_: Any) -> ToolResult:
    baseline_metrics = safe_read_json(str(REPORTS_METRICS_DIR / "baseline_metrics.json"))
    model_metrics = safe_read_json(str(REPORTS_METRICS_DIR / "model_metrics.json"))
    metadata = safe_read_json(str(MODELS_ARTIFACTS_DIR / "category_demand_forecast_metadata.json"))
    return ToolResult(
        name="get_forecast_summary",
        source="baseline_metrics.json, model_metrics.json, category_demand_forecast_metadata.json",
        data=to_jsonable(
            {
                "selected_model": metadata.get("selected_model_name"),
                "selected_model_type": metadata.get("selected_model_type"),
                "selection_reason": metadata.get("selection_reason"),
                "baseline_metrics": baseline_metrics,
                "model_metrics": model_metrics,
                "test_period": {
                    "start_date": metadata.get("test_week_start_min"),
                    "end_date": metadata.get("test_week_start_max"),
                },
            }
        ),
        warnings=[
            "Forecast output is weekly category/subcategory demand, not an exact SKU-level stock recommendation."
        ],
    )


def get_next_week_forecast(
    *,
    language: str = "en",
    category: str | None = None,
    sub_category: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> ToolResult:
    forecast = safe_read_csv(str(REPORTS_TABLES_DIR / "next_week_forecast_category_weekly.csv"))
    forecast = filter_by_category(forecast, category=category, sub_category=sub_category)
    forecast = forecast.sort_values("forecast_quantity", ascending=False)
    return ToolResult(
        name="get_next_week_forecast",
        source="next_week_forecast_category_weekly.csv",
        data={"records": _records(forecast, limit=limit), "count": int(len(forecast))},
        warnings=[
            "Forecast output is weekly category/subcategory demand, not an exact SKU-level stock recommendation."
        ],
    )


def get_demand_attention(
    *,
    language: str = "en",
    category: str | None = None,
    sub_category: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> ToolResult:
    attention = safe_read_csv(str(REPORTS_TABLES_DIR / "demand_attention_list.csv"))
    attention = filter_by_category(attention, category=category, sub_category=sub_category)
    attention = attention.sort_values(["attention_score", "forecast_quantity"], ascending=[False, False])
    attention = _english_attention_columns(attention)
    return ToolResult(
        name="get_demand_attention",
        source="demand_attention_list.csv",
        data={"records": _records(attention, limit=limit), "count": int(len(attention))},
        warnings=[
            "Demand attention is a planning signal, not an exact restock command.",
            "Forecast output is weekly category/subcategory demand, not an exact SKU-level stock recommendation.",
        ],
    )


def get_business_summary(*, language: str = "en", limit: int = DEFAULT_LIMIT, **_: Any) -> ToolResult:
    payload = safe_read_json(str(_business_insights_path()))
    summary = _english_summary(payload)
    return ToolResult(
        name="get_business_summary",
        source=_business_insights_path().name,
        data=to_jsonable(
            {
                "summary": summary,
                "metadata": payload.get("metadata", {}),
            }
        ),
        warnings=summary.get("warnings", []),
    )


SAFE_TOOLS: dict[str, Callable[..., ToolResult]] = {
    "get_kpis": get_kpis,
    "get_category_growth": get_category_growth,
    "get_discount_lift": get_discount_lift,
    "get_price_summary": get_price_summary,
    "get_forecast_summary": get_forecast_summary,
    "get_next_week_forecast": get_next_week_forecast,
    "get_demand_attention": get_demand_attention,
    "get_business_summary": get_business_summary,
}

SAFE_TOOL_NAMES = tuple(SAFE_TOOLS)
