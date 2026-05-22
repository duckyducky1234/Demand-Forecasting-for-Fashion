from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

GROUP_COLS = ["category", "sub_category"]


def safe_growth_pct(current: float | int | None, previous: float | int | None) -> float:
    if current is None or previous is None or pd.isna(current) or pd.isna(previous):
        return 0.0
    previous = float(previous)
    current = float(current)
    if previous == 0:
        if current == 0:
            return 0.0
        return 0.0
    return (current - previous) / abs(previous)


def determine_trend_label(
    wow_quantity_growth_pct: float | None,
    mom_quantity_growth_pct: float | None,
    recent_quantities: pd.Series | list[float] | np.ndarray,
) -> str:
    if wow_quantity_growth_pct is None or mom_quantity_growth_pct is None:
        return "insufficient_data"

    recent = pd.Series(recent_quantities, dtype=float).dropna()
    if recent.size < 4:
        return "insufficient_data"

    mean_quantity = float(recent.mean())
    if mean_quantity == 0:
        return "insufficient_data"

    volatility = float(recent.std(ddof=0) / mean_quantity) if mean_quantity else 0.0
    wow = float(wow_quantity_growth_pct)
    mom = float(mom_quantity_growth_pct)

    if volatility >= 0.55 and (abs(wow) >= 0.15 or abs(mom) >= 0.15):
        return "volatile"
    if wow >= 0.18 and mom >= 0.12:
        return "fast_growing"
    if wow >= 0.06 and mom >= 0.04:
        return "growing"
    if wow <= -0.10 and mom <= -0.06:
        return "declining"
    if abs(wow) <= 0.05 and abs(mom) <= 0.05:
        return "stable"
    if volatility >= 0.35:
        return "volatile"
    if wow > 0 or mom > 0:
        return "growing"
    return "declining"


def build_category_growth(weekly_df: pd.DataFrame, monthly_df: pd.DataFrame) -> pd.DataFrame:
    weekly = weekly_df.copy().sort_values(GROUP_COLS + ["week_start"]).reset_index(drop=True)
    monthly = monthly_df.copy().sort_values(GROUP_COLS + ["month_start"]).reset_index(drop=True)
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    monthly["month_start"] = pd.to_datetime(monthly["month_start"])

    weekly_recent = weekly.groupby(GROUP_COLS, dropna=False).tail(2).copy()
    weekly_recent["week_rank"] = weekly_recent.groupby(GROUP_COLS, dropna=False).cumcount()
    latest_week = weekly_recent.loc[weekly_recent["week_rank"] == 1].copy()
    previous_week = weekly_recent.loc[weekly_recent["week_rank"] == 0].copy()
    latest_week = latest_week.rename(
        columns={
            "week_start": "latest_week_start",
            "quantity": "latest_week_quantity",
            "revenue": "latest_week_revenue",
        }
    )
    previous_week = previous_week.rename(
        columns={
            "quantity": "previous_week_quantity",
            "revenue": "previous_week_revenue",
        }
    )

    monthly_recent = monthly.groupby(GROUP_COLS, dropna=False).tail(2).copy()
    monthly_recent["month_rank"] = monthly_recent.groupby(GROUP_COLS, dropna=False).cumcount()
    latest_month = monthly_recent.loc[monthly_recent["month_rank"] == 1].copy()
    previous_month = monthly_recent.loc[monthly_recent["month_rank"] == 0].copy()
    latest_month = latest_month.rename(
        columns={
            "month_start": "latest_month_start",
            "quantity": "latest_month_quantity",
        }
    )
    previous_month = previous_month.rename(columns={"quantity": "previous_month_quantity"})

    growth = latest_week[GROUP_COLS + ["latest_week_start", "latest_week_quantity", "latest_week_revenue"]].merge(
        previous_week[GROUP_COLS + ["previous_week_quantity", "previous_week_revenue"]],
        on=GROUP_COLS,
        how="left",
    )
    growth = growth.merge(
        latest_month[GROUP_COLS + ["latest_month_start", "latest_month_quantity"]],
        on=GROUP_COLS,
        how="left",
    )
    growth = growth.merge(
        previous_month[GROUP_COLS + ["previous_month_quantity"]],
        on=GROUP_COLS,
        how="left",
    )

    growth["wow_quantity_growth_pct"] = growth.apply(
        lambda row: safe_growth_pct(row["latest_week_quantity"], row["previous_week_quantity"]),
        axis=1,
    )
    growth["mom_quantity_growth_pct"] = growth.apply(
        lambda row: safe_growth_pct(row["latest_month_quantity"], row["previous_month_quantity"]),
        axis=1,
    )
    growth["wow_revenue_growth_pct"] = growth.apply(
        lambda row: safe_growth_pct(row["latest_week_revenue"], row["previous_week_revenue"]),
        axis=1,
    )

    recent_week_values = (
        weekly.groupby(GROUP_COLS, dropna=False)["quantity"].apply(lambda s: s.tail(8).reset_index(drop=True))
    )
    recent_map: dict[tuple[str, str], pd.Series] = {
        key: values for key, values in recent_week_values.groupby(level=[0, 1], sort=False)
    }

    growth["trend_label"] = growth.apply(
        lambda row: determine_trend_label(
            row["wow_quantity_growth_pct"],
            row["mom_quantity_growth_pct"],
            recent_map.get((row["category"], row["sub_category"]), pd.Series(dtype=float)),
        ),
        axis=1,
    )
    return growth.sort_values(["trend_label", "wow_quantity_growth_pct"], ascending=[True, False]).reset_index(drop=True)


def latest_complete_periods(max_observed_date: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    max_observed_date = pd.Timestamp(max_observed_date)
    current_week_start = max_observed_date.normalize() - pd.to_timedelta(max_observed_date.weekday(), unit="D")
    latest_complete_week_start = current_week_start if max_observed_date.weekday() == 6 else current_week_start - pd.Timedelta(days=7)

    current_month_start = max_observed_date.to_period("M").to_timestamp()
    month_end = (current_month_start + pd.offsets.MonthEnd(0)).normalize()
    latest_complete_month_start = current_month_start if max_observed_date.normalize() == month_end else (
        current_month_start - pd.offsets.MonthBegin(1)
    )
    return latest_complete_week_start, latest_complete_month_start


def build_category_growth_for_complete_periods(
    weekly_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    *,
    max_observed_date: pd.Timestamp,
) -> pd.DataFrame:
    latest_complete_week_start, latest_complete_month_start = latest_complete_periods(max_observed_date)
    weekly_filtered = weekly_df.loc[pd.to_datetime(weekly_df["week_start"]) <= latest_complete_week_start].copy()
    monthly_filtered = monthly_df.loc[pd.to_datetime(monthly_df["month_start"]) <= latest_complete_month_start].copy()
    return build_category_growth(weekly_filtered, monthly_filtered)


def compute_attention_score(
    *,
    forecast_quantity: float,
    recent_avg_quantity: float,
    recent_growth_signal: str,
    reliability_label: str,
    trend_label: str,
) -> tuple[int, str]:
    score = 0
    if recent_avg_quantity and recent_avg_quantity > 0:
        ratio = forecast_quantity / recent_avg_quantity
        if ratio >= 1.5:
            score += 35
        elif ratio >= 1.2:
            score += 25
        elif ratio >= 1.0:
            score += 15

    score += {
        "fast_growing": 30,
        "growing": 20,
        "stable": 10,
        "declining": 8,
        "volatile": 15,
        "insufficient_data": 5,
    }.get(trend_label, 0)

    score += {"up": 15, "flat": 5, "down": -5}.get(str(recent_growth_signal), 0)
    score += {"high": 15, "medium": 8, "low": 0}.get(str(reliability_label), 0)

    if str(reliability_label) == "low":
        return max(score, 0), "uncertain"
    if score >= 60:
        return score, "high_priority"
    if score >= 40:
        return score, "monitor"
    if score >= 25:
        return score, "stable"
    return score, "low_priority"


def _suggested_action(label: str) -> str:
    return {
        "high_priority": "Watch this segment closely next week and prioritize planning attention here.",
        "monitor": "Monitor this segment because demand signals are shifting meaningfully.",
        "stable": "Demand looks relatively steady, so normal business monitoring is reasonable.",
        "low_priority": "There is no strong sign that this segment needs urgent planning focus now.",
        "uncertain": "Reliability is limited, so treat this as a watch signal rather than a strong action cue.",
    }.get(label, "Review this segment before making a stronger business decision.")


def build_demand_attention_list(
    next_week_forecast_df: pd.DataFrame,
    category_growth_df: pd.DataFrame,
) -> pd.DataFrame:
    merged = next_week_forecast_df.merge(
        category_growth_df[GROUP_COLS + ["trend_label"]],
        on=GROUP_COLS,
        how="left",
    )

    score_label_pairs = merged.apply(
        lambda row: compute_attention_score(
            forecast_quantity=float(row["forecast_quantity"]),
            recent_avg_quantity=float(row["recent_avg_quantity"]),
            recent_growth_signal=str(row["recent_growth_signal"]),
            reliability_label=str(row["reliability_label"]),
            trend_label=str(row["trend_label"]),
        ),
        axis=1,
    )
    merged["attention_score"] = [pair[0] for pair in score_label_pairs]
    merged["attention_label"] = [pair[1] for pair in score_label_pairs]
    merged["suggested_action"] = merged["attention_label"].map(_suggested_action)

    columns = [
        "category",
        "sub_category",
        "forecast_week_start",
        "forecast_quantity",
        "recent_avg_quantity",
        "recent_growth_signal",
        "reliability_label",
        "trend_label",
        "attention_score",
        "attention_label",
        "suggested_action",
    ]
    return merged[columns].sort_values(["attention_score", "forecast_quantity"], ascending=[False, False]).reset_index(drop=True)
