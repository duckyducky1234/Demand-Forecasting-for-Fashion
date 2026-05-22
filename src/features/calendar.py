from __future__ import annotations

import pandas as pd


def add_calendar_features(df: pd.DataFrame, date_col: str = "week_start") -> pd.DataFrame:
    result = df.copy()
    week_start = pd.to_datetime(result[date_col])
    result["year"] = week_start.dt.year.astype("int64")
    result["month"] = week_start.dt.month.astype("int64")
    result["quarter"] = week_start.dt.quarter.astype("int64")
    result["week_of_year"] = week_start.dt.isocalendar().week.astype("int64")
    min_week = week_start.min()
    result["week_index"] = ((week_start - min_week).dt.days // 7).astype("int64")
    return result
