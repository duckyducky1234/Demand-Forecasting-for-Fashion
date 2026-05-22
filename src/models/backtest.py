from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class TimeSplit:
    train_df: pd.DataFrame
    test_df: pd.DataFrame
    split_week: pd.Timestamp


def time_based_train_test_split(
    df: pd.DataFrame,
    *,
    date_col: str = "week_start",
    train_ratio: float = 0.8,
) -> TimeSplit:
    unique_weeks = pd.Index(sorted(pd.to_datetime(df[date_col]).unique()))
    if len(unique_weeks) < 2:
        raise ValueError("At least two unique weeks are required for time-based splitting.")
    split_index = max(1, min(len(unique_weeks) - 1, int(len(unique_weeks) * train_ratio)))
    train_weeks = unique_weeks[:split_index]
    test_weeks = unique_weeks[split_index:]
    train_df = df.loc[df[date_col].isin(train_weeks)].copy()
    test_df = df.loc[df[date_col].isin(test_weeks)].copy()
    return TimeSplit(train_df=train_df, test_df=test_df, split_week=pd.Timestamp(test_weeks.min()))


def rolling_origin_splits(
    df: pd.DataFrame,
    *,
    date_col: str = "week_start",
    initial_train_weeks: int,
    horizon_weeks: int = 4,
    step_weeks: int = 4,
    max_folds: int | None = None,
) -> list[TimeSplit]:
    unique_weeks = pd.Index(sorted(pd.to_datetime(df[date_col]).unique()))
    splits: list[TimeSplit] = []
    train_end = initial_train_weeks
    while train_end < len(unique_weeks):
        test_end = min(train_end + horizon_weeks, len(unique_weeks))
        train_weeks = unique_weeks[:train_end]
        test_weeks = unique_weeks[train_end:test_end]
        if len(test_weeks) == 0:
            break
        splits.append(
            TimeSplit(
                train_df=df.loc[df[date_col].isin(train_weeks)].copy(),
                test_df=df.loc[df[date_col].isin(test_weeks)].copy(),
                split_week=pd.Timestamp(test_weeks.min()),
            )
        )
        if max_folds is not None and len(splits) >= max_folds:
            break
        train_end += step_weeks
    return splits
