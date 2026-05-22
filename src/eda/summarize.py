from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_MARTS_DIR = ROOT_DIR / "data" / "marts"
REPORTS_TABLES_DIR = ROOT_DIR / "reports" / "tables"

FORBIDDEN_PII_COLUMNS = {"name", "email", "telephone", "date_of_birth"}


def load_marts(marts_dir: Path = DEFAULT_MARTS_DIR) -> dict[str, Any]:
    fact = pd.read_parquet(marts_dir / "fact_transactions_enriched.parquet")
    weekly = pd.read_parquet(marts_dir / "weekly_category_demand.parquet")
    monthly = pd.read_parquet(marts_dir / "monthly_category_demand.parquet")
    kpis = pd.read_parquet(marts_dir / "dashboard_kpis.parquet")
    chatbot_safe_metrics = json.loads((marts_dir / "chatbot_safe_metrics.json").read_text(encoding="utf-8"))

    for name, frame in {
        "fact_transactions_enriched": fact,
        "weekly_category_demand": weekly,
        "monthly_category_demand": monthly,
        "dashboard_kpis": kpis,
    }.items():
        assert_no_pii_columns(frame, name)

    return {
        "fact": fact,
        "weekly": weekly,
        "monthly": monthly,
        "kpis": kpis,
        "chatbot_safe_metrics": chatbot_safe_metrics,
    }


def assert_no_pii_columns(df: pd.DataFrame, dataset_name: str) -> None:
    found = sorted(FORBIDDEN_PII_COLUMNS.intersection(df.columns))
    if found:
        raise ValueError(f"{dataset_name} contains forbidden PII columns: {found}")


def _normalize_text_series(series: pd.Series) -> pd.Series:
    return (
        series.fillna("unknown")
        .astype("string")
        .str.strip()
        .replace({"": "unknown", "<NA>": "unknown"})
    )


def _safe_number(value: Any, digits: int = 2) -> float:
    if value is None or pd.isna(value):
        return 0.0
    return round(float(value), digits)


def _series_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    records = df.to_dict(orient="records")
    clean_records: list[dict[str, Any]] = []
    for record in records:
        clean_record: dict[str, Any] = {}
        for key, value in record.items():
            if isinstance(value, pd.Timestamp):
                clean_record[key] = value.date().isoformat()
            elif isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
                clean_record[key] = None
            else:
                clean_record[key] = value
        clean_records.append(clean_record)
    return clean_records


def build_dataset_overview(
    fact: pd.DataFrame,
    weekly: pd.DataFrame,
    monthly: pd.DataFrame,
    kpis: pd.DataFrame,
) -> dict[str, Any]:
    overview_row = kpis.iloc[0].to_dict() if not kpis.empty else {}
    min_date = pd.to_datetime(fact["date"]).min()
    max_date = pd.to_datetime(fact["date"]).max()

    return {
        "fact_rows": int(len(fact)),
        "weekly_rows": int(len(weekly)),
        "monthly_rows": int(len(monthly)),
        "date_range": {
            "min_date": min_date.date().isoformat() if pd.notna(min_date) else None,
            "max_date": max_date.date().isoformat() if pd.notna(max_date) else None,
            "weeks": int(pd.to_datetime(weekly["week_start"]).nunique()) if "week_start" in weekly.columns else 0,
            "months": int(pd.to_datetime(monthly["month_start"]).nunique()) if "month_start" in monthly.columns else 0,
        },
        "total_revenue": _safe_number(overview_row.get("revenue")),
        "total_quantity_sold": _safe_number(overview_row.get("quantity")),
        "total_orders_transactions": int(overview_row.get("orders", 0) or 0),
        "avg_order_value": _safe_number(overview_row.get("avg_order_value")),
        "overall_discount_rate": _safe_number(overview_row.get("discount_rate"), digits=4),
        "gross_margin_estimate": _safe_number(overview_row.get("gross_margin_estimate")),
        "number_of_categories": int(_normalize_text_series(fact["category"]).nunique()),
        "number_of_subcategories": int(_normalize_text_series(fact["sub_category"]).nunique()),
        "number_of_stores": int(fact["store_id"].nunique()),
        "top_category": overview_row.get("top_category"),
        "top_subcategory": overview_row.get("top_sub_category"),
        "available_optional_dimensions": {
            "color": bool("product_color" in fact.columns or "color" in fact.columns),
            "size": bool("size" in fact.columns or "product_sizes" in fact.columns),
            "store_geo": bool({"store_name", "city", "country"}.intersection(fact.columns)),
        },
    }


def build_trend_table(monthly: pd.DataFrame) -> pd.DataFrame:
    trend = (
        monthly.groupby("month_start", dropna=False)
        .agg(
            revenue=("revenue", "sum"),
            quantity=("quantity", "sum"),
            gross_margin_estimate=("gross_margin_estimate", "sum"),
            transaction_count=("transaction_count", "sum"),
        )
        .reset_index()
        .sort_values("month_start")
    )
    trend["avg_unit_price"] = trend["revenue"] / trend["quantity"].where(trend["quantity"] != 0, pd.NA)
    trend["avg_unit_price"] = trend["avg_unit_price"].fillna(0.0)
    return trend


def _aggregate_ranked_table(
    df: pd.DataFrame,
    group_cols: list[str],
    name_map: dict[str, str] | None = None,
    top_n: int = 10,
) -> pd.DataFrame:
    ranked = (
        df.groupby(group_cols, dropna=False)
        .agg(
            revenue=("line_total", "sum"),
            quantity=("quantity", "sum"),
            transactions=("invoice_id", "nunique"),
            avg_unit_price=("unit_price", "mean"),
            avg_discount=("discount", "mean"),
            gross_margin_estimate=("gross_margin_estimate", "sum"),
        )
        .reset_index()
        .sort_values(["revenue", "quantity"], ascending=[False, False])
        .head(top_n)
        .reset_index(drop=True)
    )
    if name_map:
        ranked = ranked.rename(columns=name_map)
    return ranked


def build_top_categories(fact: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    ranked = _aggregate_ranked_table(fact, ["category"], top_n=top_n)
    ranked["rank_by_revenue"] = range(1, len(ranked) + 1)
    return ranked[
        [
            "rank_by_revenue",
            "category",
            "revenue",
            "quantity",
            "transactions",
            "avg_unit_price",
            "avg_discount",
            "gross_margin_estimate",
        ]
    ]


def build_top_subcategories(fact: pd.DataFrame, top_n: int = 15) -> pd.DataFrame:
    ranked = _aggregate_ranked_table(fact, ["category", "sub_category"], top_n=top_n)
    ranked["rank_by_revenue"] = range(1, len(ranked) + 1)
    return ranked[
        [
            "rank_by_revenue",
            "category",
            "sub_category",
            "revenue",
            "quantity",
            "transactions",
            "avg_unit_price",
            "avg_discount",
            "gross_margin_estimate",
        ]
    ]


def build_top_colors(fact: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    color_source = "product_color" if "product_color" in fact.columns else "color"
    enriched = fact.copy()
    enriched["color_group"] = _normalize_text_series(enriched[color_source])
    return _aggregate_ranked_table(
        enriched,
        ["color_group"],
        name_map={"color_group": "color"},
        top_n=top_n,
    )


def build_top_sizes(fact: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    size_source = "size" if "size" in fact.columns else "product_sizes"
    enriched = fact.copy()
    enriched["size_group"] = _normalize_text_series(enriched[size_source])
    return _aggregate_ranked_table(
        enriched,
        ["size_group"],
        name_map={"size_group": "size"},
        top_n=top_n,
    )


def build_top_stores(fact: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    group_cols = [column for column in ["store_id", "store_name", "city", "country"] if column in fact.columns]
    return _aggregate_ranked_table(fact, group_cols, top_n=top_n)


def build_discount_behavior(fact: pd.DataFrame) -> dict[str, Any]:
    working = fact.copy()
    working["is_discounted"] = working["discount"].fillna(0).gt(0)
    working["discount_bucket"] = pd.cut(
        working["discount"].fillna(0.0),
        bins=[-0.001, 0.0, 0.1, 0.2, 0.4, 1.0],
        labels=["0%", "1-10%", "11-20%", "21-40%", "40%+"],
    )

    bucket_table = (
        working.groupby("discount_bucket", observed=False, dropna=False)
        .agg(
            line_count=("invoice_id", "count"),
            revenue=("line_total", "sum"),
            quantity=("quantity", "sum"),
            avg_unit_price=("unit_price", "mean"),
            avg_margin=("gross_margin_estimate", "mean"),
        )
        .reset_index()
    )

    gross_revenue_total = working["gross_revenue"].sum()
    discount_amount_total = working["discount_amount"].sum()

    return {
        "discounted_line_share": _safe_number(working["is_discounted"].mean(), digits=4),
        "discounted_revenue_share": _safe_number(
            working.loc[working["is_discounted"], "line_total"].sum() / working["line_total"].sum(),
            digits=4,
        )
        if float(working["line_total"].sum()) != 0.0
        else 0.0,
        "avg_discount": _safe_number(working["discount"].fillna(0.0).mean(), digits=4),
        "discount_rate_from_revenue": _safe_number(
            discount_amount_total / gross_revenue_total if gross_revenue_total else 0.0,
            digits=4,
        ),
        "bucket_table": bucket_table,
    }


def build_price_overview(fact: pd.DataFrame) -> dict[str, Any]:
    unit_price = fact["unit_price"].dropna()
    weighted_avg_price = (
        float((fact["unit_price"] * fact["quantity"]).sum() / fact["quantity"].sum()) if fact["quantity"].sum() else 0.0
    )
    return {
        "avg_unit_price": _safe_number(unit_price.mean()),
        "median_unit_price": _safe_number(unit_price.median()),
        "min_unit_price": _safe_number(unit_price.min()),
        "max_unit_price": _safe_number(unit_price.max()),
        "p90_unit_price": _safe_number(unit_price.quantile(0.9)),
        "weighted_avg_unit_price": _safe_number(weighted_avg_price),
        "avg_gross_margin_per_line": _safe_number(fact["gross_margin_estimate"].mean()),
        "gross_margin_total": _safe_number(fact["gross_margin_estimate"].sum()),
    }


def build_store_geo_summary(fact: pd.DataFrame) -> dict[str, pd.DataFrame]:
    summaries: dict[str, pd.DataFrame] = {}
    for column in ["store_name", "city", "country"]:
        if column not in fact.columns:
            continue
        summaries[column] = _aggregate_ranked_table(
            fact.assign(**{column: _normalize_text_series(fact[column])}),
            [column],
            top_n=10,
        )
    return summaries


def build_forecast_readiness(
    weekly: pd.DataFrame,
    min_weeks_history: int = 26,
    min_completeness_ratio: float = 0.65,
) -> pd.DataFrame:
    weekly = weekly.copy()
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    all_weeks = pd.date_range(weekly["week_start"].min(), weekly["week_start"].max(), freq="W-MON")
    total_available_weeks = len(all_weeks)

    readiness = (
        weekly.groupby(["category", "sub_category"], dropna=False)
        .agg(
            weeks_observed=("week_start", "nunique"),
            total_quantity=("quantity", "sum"),
            total_revenue=("revenue", "sum"),
            avg_weekly_quantity=("quantity", "mean"),
            avg_weekly_revenue=("revenue", "mean"),
        )
        .reset_index()
    )
    readiness["total_available_weeks"] = total_available_weeks
    readiness["missing_weeks"] = total_available_weeks - readiness["weeks_observed"]
    readiness["completeness_ratio"] = readiness["weeks_observed"] / readiness["total_available_weeks"].where(
        readiness["total_available_weeks"] != 0,
        pd.NA,
    )
    readiness["completeness_ratio"] = readiness["completeness_ratio"].fillna(0.0)
    readiness["enough_history"] = (
        readiness["weeks_observed"].ge(min_weeks_history)
        & readiness["completeness_ratio"].ge(min_completeness_ratio)
    )
    readiness["sparse_series"] = ~readiness["enough_history"]
    readiness["recommended_scope"] = readiness["enough_history"].map(
        {True: "Ready for M6 weekly forecasting", False: "Too sparse for initial M6 scope"}
    )
    readiness["readiness_reason"] = readiness.apply(_readiness_reason, axis=1)
    readiness = readiness.sort_values(
        ["enough_history", "total_revenue", "weeks_observed"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    return readiness


def _readiness_reason(row: pd.Series) -> str:
    reasons: list[str] = []
    if row["weeks_observed"] < 26:
        reasons.append("short history")
    if row["completeness_ratio"] < 0.65:
        reasons.append("many missing weeks")
    if not reasons:
        reasons.append("sufficient weekly coverage")
    return ", ".join(reasons)


def summarize_forecast_readiness(readiness: pd.DataFrame) -> dict[str, Any]:
    ready = readiness.loc[readiness["enough_history"]]
    sparse = readiness.loc[readiness["sparse_series"]]
    return {
        "series_count": int(len(readiness)),
        "ready_series_count": int(len(ready)),
        "sparse_series_count": int(len(sparse)),
        "ready_share": _safe_number(len(ready) / len(readiness) if len(readiness) else 0.0, digits=4),
        "recommended_scope_for_m6": _series_to_records(
            ready[["category", "sub_category", "weeks_observed", "completeness_ratio", "total_revenue"]].head(15)
        ),
        "too_sparse_for_m6": _series_to_records(
            sparse[["category", "sub_category", "weeks_observed", "completeness_ratio", "total_revenue"]].head(15)
        ),
    }


def build_business_summary_markdown(summary: dict[str, Any]) -> str:
    overview = summary["dataset_overview"]
    forecast_summary = summary["forecast_readiness_summary"]
    top_categories = summary["top_categories"][:3]
    top_subcategories = summary["top_subcategories"][:3]
    discount_behavior = summary["discount_behavior"]
    price_overview = summary["price_overview"]

    def _top_lines(items: list[dict[str, Any]], keys: list[str]) -> str:
        lines = []
        for item in items:
            label = " - ".join(str(item[key]) for key in keys)
            lines.append(f"- {label}: revenue {item['revenue']:,.2f}, quantity {item['quantity']:,.0f}")
        return "\n".join(lines) if lines else "- Not available"

    return f"""# Business Summary

This EDA is generated from validated marts, not from raw source files. Total revenue is {overview['total_revenue']:,.2f}, total quantity sold is {overview['total_quantity_sold']:,.0f}, and total orders/transactions are {overview['total_orders_transactions']:,}. The data spans {overview['date_range']['min_date']} to {overview['date_range']['max_date']}, covering {overview['number_of_categories']} categories, {overview['number_of_subcategories']} subcategories, and {overview['number_of_stores']} stores.

Top categories by revenue:
{_top_lines(top_categories, ['category'])}

Top subcategories by revenue:
{_top_lines(top_subcategories, ['category', 'sub_category'])}

Discount behavior shows that {discount_behavior['discounted_line_share']:.2%} of lines were discounted, while discounted lines contributed {discount_behavior['discounted_revenue_share']:.2%} of revenue. This is useful for commercial monitoring, but it should not be treated as proof that discounts directly caused stronger sales.

Average unit price is {price_overview['avg_unit_price']:,.2f}, median unit price is {price_overview['median_unit_price']:,.2f}, and estimated gross margin is {price_overview['gross_margin_total']:,.2f}. Small shop owners and distributors should focus on category groups that combine steady revenue with healthy margin.

For M6, {forecast_summary['ready_series_count']} category/subcategory series have enough weekly history for initial forecasting, while {forecast_summary['sparse_series_count']} remain too sparse or too incomplete. The first forecasting scope should prioritize series with stronger weekly coverage and meaningful revenue.

Note: negative `line_total` transactions were excluded from demand forecasting because they represent negative revenue transactions, likely returns, refunds, or accounting corrections. This report does not expose customer PII such as name, email, telephone, or exact date of birth.
"""


def build_eda_summary_payload(
    fact: pd.DataFrame,
    weekly: pd.DataFrame,
    monthly: pd.DataFrame,
    kpis: pd.DataFrame,
) -> dict[str, Any]:
    dataset_overview = build_dataset_overview(fact, weekly, monthly, kpis)
    trend_table = build_trend_table(monthly)
    top_categories = build_top_categories(fact)
    top_subcategories = build_top_subcategories(fact)
    top_colors = build_top_colors(fact)
    top_sizes = build_top_sizes(fact)
    top_stores = build_top_stores(fact)
    discount_behavior = build_discount_behavior(fact)
    price_overview = build_price_overview(fact)
    store_geo_summary = build_store_geo_summary(fact)
    forecast_readiness = build_forecast_readiness(weekly)
    forecast_readiness_summary = summarize_forecast_readiness(forecast_readiness)

    return {
        "dataset_overview": dataset_overview,
        "trend_table": _series_to_records(trend_table),
        "top_categories": _series_to_records(top_categories),
        "top_subcategories": _series_to_records(top_subcategories),
        "top_colors": _series_to_records(top_colors),
        "top_sizes": _series_to_records(top_sizes),
        "top_stores": _series_to_records(top_stores),
        "discount_behavior": {
            "discounted_line_share": discount_behavior["discounted_line_share"],
            "discounted_revenue_share": discount_behavior["discounted_revenue_share"],
            "avg_discount": discount_behavior["avg_discount"],
            "discount_rate_from_revenue": discount_behavior["discount_rate_from_revenue"],
            "bucket_table": _series_to_records(discount_behavior["bucket_table"]),
        },
        "price_overview": price_overview,
        "store_geo_summary": {name: _series_to_records(table) for name, table in store_geo_summary.items()},
        "forecast_readiness_summary": forecast_readiness_summary,
        "business_summary": build_business_summary_markdown(
            {
                "dataset_overview": dataset_overview,
                "forecast_readiness_summary": forecast_readiness_summary,
                "top_categories": _series_to_records(top_categories),
                "top_subcategories": _series_to_records(top_subcategories),
                "discount_behavior": {
                    "discounted_line_share": discount_behavior["discounted_line_share"],
                    "discounted_revenue_share": discount_behavior["discounted_revenue_share"],
                },
                "price_overview": price_overview,
            }
        ),
    }
