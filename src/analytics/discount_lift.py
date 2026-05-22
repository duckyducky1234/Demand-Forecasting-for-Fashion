from __future__ import annotations

import numpy as np
import pandas as pd


def _safe_pct(numerator: float, denominator: float) -> float:
    if denominator == 0 or pd.isna(denominator):
        return 0.0
    return numerator / denominator


def _interpretation_label(
    discounted_line_count: float,
    non_discounted_line_count: float,
    lift_quantity_pct: float,
) -> str:
    if discounted_line_count == 0 or non_discounted_line_count == 0:
        return "insufficient_data"
    if lift_quantity_pct >= 0.15:
        return "positive_association"
    if lift_quantity_pct <= -0.15:
        return "negative_association"
    if abs(lift_quantity_pct) <= 0.05:
        return "neutral_association"
    return "mixed_association"


def build_discount_lift_table(fact_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    fact = fact_df.copy()
    fact["week_start"] = pd.to_datetime(fact["week_start"])
    fact["is_discounted"] = fact["discount"].fillna(0.0).gt(0)

    weekly_assoc = (
        fact.groupby(["week_start", *group_cols, "is_discounted"], dropna=False)
        .agg(
            quantity=("quantity", "sum"),
            revenue=("line_total", "sum"),
            line_count=("quantity", "size"),
            discount_amount=("discount_amount", "sum"),
            gross_revenue=("gross_revenue", "sum"),
        )
        .reset_index()
    )

    pivot = weekly_assoc.pivot_table(
        index=["week_start", *group_cols],
        columns="is_discounted",
        values=["quantity", "revenue", "line_count", "discount_amount", "gross_revenue"],
        aggfunc="sum",
        fill_value=0.0,
    )
    pivot.columns = [
        f"{metric}_{'discounted' if discounted else 'non_discounted'}" for metric, discounted in pivot.columns.to_flat_index()
    ]
    pivot = pivot.reset_index()

    for column in [
        "quantity_discounted",
        "quantity_non_discounted",
        "revenue_discounted",
        "revenue_non_discounted",
        "line_count_discounted",
        "line_count_non_discounted",
        "discount_amount_discounted",
        "gross_revenue_discounted",
        "gross_revenue_non_discounted",
    ]:
        if column not in pivot.columns:
            pivot[column] = 0.0

    summary = (
        pivot.groupby(group_cols, dropna=False)
        .agg(
            discounted_quantity=("quantity_discounted", "sum"),
            non_discounted_quantity=("quantity_non_discounted", "sum"),
            discounted_revenue=("revenue_discounted", "sum"),
            non_discounted_revenue=("revenue_non_discounted", "sum"),
            avg_quantity_discounted_period=("quantity_discounted", lambda s: float(s.loc[s > 0].mean()) if (s > 0).any() else 0.0),
            avg_quantity_non_discounted_period=("quantity_non_discounted", lambda s: float(s.loc[s > 0].mean()) if (s > 0).any() else 0.0),
            discounted_line_count=("line_count_discounted", "sum"),
            non_discounted_line_count=("line_count_non_discounted", "sum"),
            total_discount_amount=("discount_amount_discounted", "sum"),
            total_gross_revenue_discounted=("gross_revenue_discounted", "sum"),
            total_gross_revenue_non_discounted=("gross_revenue_non_discounted", "sum"),
        )
        .reset_index()
    )

    summary["lift_quantity_abs"] = (
        summary["avg_quantity_discounted_period"] - summary["avg_quantity_non_discounted_period"]
    )
    summary["lift_quantity_pct"] = summary.apply(
        lambda row: 0.0
        if row["discounted_line_count"] == 0 or row["non_discounted_line_count"] == 0
        else _safe_pct(row["lift_quantity_abs"], row["avg_quantity_non_discounted_period"]),
        axis=1,
    )
    summary["lift_quantity_abs"] = summary.apply(
        lambda row: 0.0
        if row["discounted_line_count"] == 0 or row["non_discounted_line_count"] == 0
        else row["lift_quantity_abs"],
        axis=1,
    )
    summary["discount_rate"] = summary.apply(
        lambda row: _safe_pct(
            row["total_discount_amount"],
            row["total_gross_revenue_discounted"] + row["total_gross_revenue_non_discounted"],
        ),
        axis=1,
    )
    summary["interpretation_label"] = summary.apply(
        lambda row: _interpretation_label(
            float(row["discounted_line_count"]),
            float(row["non_discounted_line_count"]),
            float(row["lift_quantity_pct"]),
        ),
        axis=1,
    )

    summary = summary.drop(columns=["total_discount_amount", "total_gross_revenue_discounted", "total_gross_revenue_non_discounted"])
    if "sub_category" not in summary.columns:
        summary["sub_category"] = "all"
    return summary


def build_discount_lift_outputs(fact_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    by_category = build_discount_lift_table(fact_df, ["category"])
    by_subcategory = build_discount_lift_table(fact_df, ["category", "sub_category"])
    return by_category, by_subcategory
