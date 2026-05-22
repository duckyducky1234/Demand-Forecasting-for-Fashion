from __future__ import annotations

import pandas as pd


def label_price_tier(avg_unit_price: float, min_unit_price: float, max_unit_price: float, low_threshold: float, high_threshold: float) -> str:
    spread_ratio = float(max_unit_price / min_unit_price) if min_unit_price not in (0, None) else float("inf")
    if spread_ratio >= 4.0:
        return "mixed"
    if avg_unit_price <= low_threshold:
        return "budget"
    if avg_unit_price >= high_threshold:
        return "premium"
    return "mid_range"


def _build_price_summary(fact_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    summary = (
        fact_df.groupby(group_cols, dropna=False)
        .agg(
            median_unit_price=("unit_price", "median"),
            min_unit_price=("unit_price", "min"),
            max_unit_price=("unit_price", "max"),
            revenue=("line_total", "sum"),
            quantity=("quantity", "sum"),
            gross_margin_estimate=("gross_margin_estimate", "sum"),
            avg_discount=("discount", "mean"),
            discount_amount=("discount_amount", "sum"),
            gross_revenue=("gross_revenue", "sum"),
        )
        .reset_index()
    )
    summary["avg_unit_price"] = summary["revenue"] / summary["quantity"].where(summary["quantity"] != 0, pd.NA)
    summary["avg_unit_price"] = summary["avg_unit_price"].fillna(0.0)
    summary["gross_margin_rate_estimate"] = summary["gross_margin_estimate"] / summary["revenue"].where(summary["revenue"] != 0, pd.NA)
    summary["gross_margin_rate_estimate"] = summary["gross_margin_rate_estimate"].fillna(0.0)
    summary["discount_rate"] = summary["discount_amount"] / summary["gross_revenue"].where(summary["gross_revenue"] != 0, pd.NA)
    summary["discount_rate"] = summary["discount_rate"].fillna(0.0)

    low_threshold = float(summary["avg_unit_price"].quantile(0.33))
    high_threshold = float(summary["avg_unit_price"].quantile(0.67))
    summary["price_tier_label"] = summary.apply(
        lambda row: label_price_tier(
            float(row["avg_unit_price"]),
            float(row["min_unit_price"]),
            float(row["max_unit_price"]),
            low_threshold,
            high_threshold,
        ),
        axis=1,
    )
    summary = summary.drop(columns=["discount_amount", "gross_revenue"])
    if "sub_category" not in summary.columns:
        summary["sub_category"] = "all"
    return summary


def build_price_outputs(fact_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    by_category = _build_price_summary(fact_df, ["category"])
    by_subcategory = _build_price_summary(fact_df, ["category", "sub_category"])
    return by_category, by_subcategory
