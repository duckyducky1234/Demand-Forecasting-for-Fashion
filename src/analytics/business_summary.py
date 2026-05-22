from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px

from src.analytics.discount_lift import build_discount_lift_outputs
from src.analytics.price_analysis import build_price_outputs
from src.analytics.product_insights import (
    build_category_growth_for_complete_periods,
    build_demand_attention_list,
    latest_complete_periods,
)

ROOT_DIR = Path(__file__).resolve().parents[2]
MARTS_DIR = ROOT_DIR / "data" / "marts"
REPORTS_TABLES_DIR = ROOT_DIR / "reports" / "tables"
REPORTS_METRICS_DIR = ROOT_DIR / "reports" / "metrics"
REPORTS_FIGURES_DIR = ROOT_DIR / "reports" / "figures"

FORBIDDEN_PII_COLUMNS = {"name", "email", "telephone", "date_of_birth"}


def assert_no_pii_columns(df: pd.DataFrame, dataset_name: str) -> None:
    found = sorted(FORBIDDEN_PII_COLUMNS.intersection(df.columns))
    if found:
        raise ValueError(f"{dataset_name} contains forbidden PII columns: {found}")


def _write_csv(df: pd.DataFrame, path: Path) -> None:
    assert_no_pii_columns(df, str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def _write_json(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_to_jsonable(payload), indent=2, ensure_ascii=False), encoding="utf-8")


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, tuple):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value) if not isinstance(value, (str, bytes, dict, list, tuple)) else False:
        return None
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return value
    return value


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_inputs() -> dict[str, Any]:
    weekly = pd.read_parquet(MARTS_DIR / "weekly_category_demand.parquet")
    monthly = pd.read_parquet(MARTS_DIR / "monthly_category_demand.parquet")
    dashboard_kpis = pd.read_parquet(MARTS_DIR / "dashboard_kpis.parquet")
    fact = pd.read_parquet(
        MARTS_DIR / "fact_transactions_enriched.parquet",
        columns=[
            "week_start",
            "month_start",
            "category",
            "sub_category",
            "unit_price",
            "quantity",
            "discount",
            "gross_revenue",
            "discount_amount",
            "line_total",
            "gross_margin_estimate",
        ],
    )
    next_week_forecast = pd.read_csv(REPORTS_TABLES_DIR / "next_week_forecast_category_weekly.csv")
    forecast_vs_actual = pd.read_csv(REPORTS_TABLES_DIR / "forecast_vs_actual_category_weekly.csv")
    baseline_metrics = _load_json(REPORTS_METRICS_DIR / "baseline_metrics.json")
    model_metrics = _load_json(REPORTS_METRICS_DIR / "model_metrics.json")
    forecast_readiness = pd.read_csv(REPORTS_TABLES_DIR / "forecast_readiness.csv")
    eda_summary = _load_json(REPORTS_TABLES_DIR / "eda_summary.json")

    for frame_name, frame in {
        "weekly": weekly,
        "monthly": monthly,
        "dashboard_kpis": dashboard_kpis,
        "fact": fact,
        "next_week_forecast": next_week_forecast,
        "forecast_vs_actual": forecast_vs_actual,
        "forecast_readiness": forecast_readiness,
    }.items():
        assert_no_pii_columns(frame, frame_name)

    return {
        "weekly": weekly,
        "monthly": monthly,
        "dashboard_kpis": dashboard_kpis,
        "fact": fact,
        "next_week_forecast": next_week_forecast,
        "forecast_vs_actual": forecast_vs_actual,
        "baseline_metrics": baseline_metrics,
        "model_metrics": model_metrics,
        "forecast_readiness": forecast_readiness,
        "eda_summary": eda_summary,
    }


def build_business_insights_payload(
    *,
    category_growth: pd.DataFrame,
    discount_by_category: pd.DataFrame,
    price_by_subcategory: pd.DataFrame,
    demand_attention: pd.DataFrame,
    baseline_metrics: dict[str, Any],
    model_metrics: dict[str, Any],
    eda_summary: dict[str, Any],
    next_week_forecast: pd.DataFrame,
) -> dict[str, Any]:
    top_growth = category_growth.sort_values("wow_quantity_growth_pct", ascending=False).head(5)
    declines = category_growth.sort_values("wow_quantity_growth_pct", ascending=True).head(5)
    strongest_discount = discount_by_category.sort_values("lift_quantity_pct", ascending=False).head(5)
    weakest_discount = discount_by_category.sort_values("lift_quantity_pct", ascending=True).head(5)
    strongest_margin = price_by_subcategory.sort_values("gross_margin_rate_estimate", ascending=False).head(5)
    top_attention = demand_attention.head(10)

    selected_model_note = (
        "seasonal_naive_52 was selected because the ML model did not clearly beat the best baseline on sMAPE, WAPE, and MASE."
    )

    summary = {
        "growth_summary": [
            f"{row.category} | {row.sub_category}: week-over-week quantity growth {row.wow_quantity_growth_pct:.2%}, trend {row.trend_label}"
            for row in top_growth.itertuples(index=False)
        ],
        "declining_summary": [
            f"{row.category} | {row.sub_category}: week-over-week quantity change {row.wow_quantity_growth_pct:.2%}, trend {row.trend_label}"
            for row in declines.itertuples(index=False)
        ],
        "discount_summary": [
            f"{row.category}: quantity lift {row.lift_quantity_pct:.2%}, interpretation {row.interpretation_label}"
            for row in strongest_discount.itertuples(index=False)
        ],
        "price_margin_summary": [
            f"{row.category} | {row.sub_category}: estimated gross margin rate {row.gross_margin_rate_estimate:.2%}, price tier {row.price_tier_label}"
            for row in strongest_margin.itertuples(index=False)
        ],
        "forecast_summary": [
            f"{row.category} | {row.sub_category}: forecast {row.forecast_quantity:,.0f}, attention {row.attention_label}, reliability {row.reliability_label}"
            for row in top_attention.itertuples(index=False)
        ],
        "selected_model_note": selected_model_note,
        "warnings": [
            "Forecast output is weekly category/subcategory demand, not an exact SKU-level stock recommendation.",
            "Discount lift is descriptive association, not causal proof.",
            "Negative line_total transactions were excluded from demand forecasting because they likely represent returns, refunds, or corrections.",
            "Customer PII is not exposed in this analytics layer.",
        ],
    }
    return {
        "metadata": {
            "dataset_overview": eda_summary["dataset_overview"],
            "selected_model": "seasonal_naive_52",
            "selected_model_note": selected_model_note,
            "best_baseline_metrics": baseline_metrics["seasonal_naive_52"]["overall_metrics"],
            "ml_metrics": model_metrics["hist_gradient_boosting"]["overall_metrics"],
            "next_forecast_week_start": str(next_week_forecast["forecast_week_start"].iloc[0]) if not next_week_forecast.empty else None,
        },
        "summary": summary,
        "summary_tables": {
            "top_growth": top_growth.to_dict(orient="records"),
            "top_declines": declines.to_dict(orient="records"),
            "discount_watch": strongest_discount.to_dict(orient="records"),
            "price_margin_watch": strongest_margin.to_dict(orient="records"),
            "demand_attention": top_attention.to_dict(orient="records"),
        },
    }


def build_business_insights_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return "\n".join(
        [
            "# Business Insights",
            "",
            "## Category/subcategory growth",
            *[f"- {line}" for line in summary["growth_summary"]],
            "",
            "## Discount behavior",
            *[f"- {line}" for line in summary["discount_summary"]],
            "",
            "## Price and margin",
            *[f"- {line}" for line in summary["price_margin_summary"]],
            "",
            "## Forecast planning signals",
            *[f"- {line}" for line in summary["forecast_summary"]],
            "",
            "## Model note",
            f"- {summary['selected_model_note']}",
            "",
            "## Warnings",
            *[f"- {line}" for line in summary["warnings"]],
        ]
    )


def _save_optional_figures(
    category_growth: pd.DataFrame,
    discount_by_subcategory: pd.DataFrame,
    price_by_subcategory: pd.DataFrame,
    demand_attention: pd.DataFrame,
) -> dict[str, str]:
    REPORTS_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, str] = {}

    growth_fig = px.bar(
        category_growth.sort_values("wow_quantity_growth_pct", ascending=False).head(15),
        x="wow_quantity_growth_pct",
        y="sub_category",
        color="category",
        title="Category/Subcategory Weekly Growth",
        labels={"wow_quantity_growth_pct": "WoW Quantity Growth %", "sub_category": "Subcategory"},
    )
    growth_path = REPORTS_FIGURES_DIR / "category_growth.html"
    growth_fig.write_html(str(growth_path), include_plotlyjs="cdn")
    outputs["category_growth"] = str(growth_path)

    discount_fig = px.bar(
        discount_by_subcategory.sort_values("lift_quantity_pct", ascending=False).head(15),
        x="lift_quantity_pct",
        y="sub_category",
        color="interpretation_label",
        title="Discount Lift by Subcategory",
        labels={"lift_quantity_pct": "Quantity Lift %", "sub_category": "Subcategory"},
    )
    discount_path = REPORTS_FIGURES_DIR / "discount_lift.html"
    discount_fig.write_html(str(discount_path), include_plotlyjs="cdn")
    outputs["discount_lift"] = str(discount_path)

    price_fig = px.scatter(
        price_by_subcategory,
        x="avg_unit_price",
        y="gross_margin_rate_estimate",
        color="category",
        size="revenue",
        hover_name="sub_category",
        title="Price and Margin Summary by Subcategory",
        labels={"avg_unit_price": "Average Unit Price", "gross_margin_rate_estimate": "Gross Margin Rate"},
    )
    price_path = REPORTS_FIGURES_DIR / "price_margin_summary.html"
    price_fig.write_html(str(price_path), include_plotlyjs="cdn")
    outputs["price_margin_summary"] = str(price_path)

    attention_fig = px.bar(
        demand_attention.head(15),
        x="attention_score",
        y="sub_category",
        color="attention_label",
        title="Demand Attention Watchlist",
        labels={"attention_score": "Attention Score", "sub_category": "Subcategory"},
    )
    attention_path = REPORTS_FIGURES_DIR / "demand_attention.html"
    attention_fig.write_html(str(attention_path), include_plotlyjs="cdn")
    outputs["demand_attention"] = str(attention_path)
    return outputs


def run_business_analytics() -> dict[str, Any]:
    inputs = load_inputs()
    max_observed_date = pd.Timestamp(inputs["eda_summary"]["dataset_overview"]["date_range"]["max_date"])
    latest_complete_week_start, latest_complete_month_start = latest_complete_periods(max_observed_date)
    category_growth = build_category_growth_for_complete_periods(
        inputs["weekly"],
        inputs["monthly"],
        max_observed_date=max_observed_date,
    )
    discount_by_category, discount_by_subcategory = build_discount_lift_outputs(inputs["fact"])
    price_by_category, price_by_subcategory = build_price_outputs(inputs["fact"])
    demand_attention = build_demand_attention_list(inputs["next_week_forecast"], category_growth)

    paths = {
        "category_growth": REPORTS_TABLES_DIR / "category_growth.csv",
        "discount_lift_by_category": REPORTS_TABLES_DIR / "discount_lift_by_category.csv",
        "discount_lift_by_subcategory": REPORTS_TABLES_DIR / "discount_lift_by_subcategory.csv",
        "price_summary_by_category": REPORTS_TABLES_DIR / "price_summary_by_category.csv",
        "price_summary_by_subcategory": REPORTS_TABLES_DIR / "price_summary_by_subcategory.csv",
        "demand_attention_list": REPORTS_TABLES_DIR / "demand_attention_list.csv",
        "business_insights_json": REPORTS_TABLES_DIR / "business_insights.json",
        "business_insights_md": REPORTS_TABLES_DIR / "business_insights.md",
    }

    _write_csv(category_growth, paths["category_growth"])
    _write_csv(discount_by_category, paths["discount_lift_by_category"])
    _write_csv(discount_by_subcategory, paths["discount_lift_by_subcategory"])
    _write_csv(price_by_category, paths["price_summary_by_category"])
    _write_csv(price_by_subcategory, paths["price_summary_by_subcategory"])
    _write_csv(demand_attention, paths["demand_attention_list"])

    payload = build_business_insights_payload(
        category_growth=category_growth,
        discount_by_category=discount_by_category,
        price_by_subcategory=price_by_subcategory,
        demand_attention=demand_attention,
        baseline_metrics=inputs["baseline_metrics"],
        model_metrics=inputs["model_metrics"],
        eda_summary=inputs["eda_summary"],
        next_week_forecast=inputs["next_week_forecast"],
    )
    _write_json(payload, paths["business_insights_json"])
    paths["business_insights_md"].write_text(build_business_insights_markdown(payload), encoding="utf-8")

    figure_paths = _save_optional_figures(category_growth, discount_by_subcategory, price_by_subcategory, demand_attention)
    return {
        "outputs": {key: str(value) for key, value in paths.items()},
        "figures": figure_paths,
        "summary": {
            "category_growth_rows": int(len(category_growth)),
            "discount_by_category_rows": int(len(discount_by_category)),
            "discount_by_subcategory_rows": int(len(discount_by_subcategory)),
            "price_by_subcategory_rows": int(len(price_by_subcategory)),
            "demand_attention_rows": int(len(demand_attention)),
            "selected_model_note": payload["metadata"]["selected_model_note"],
            "latest_complete_week_start": latest_complete_week_start.date().isoformat(),
            "latest_complete_month_start": latest_complete_month_start.date().isoformat(),
        },
    }


def main() -> None:
    print(json.dumps(run_business_analytics(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
