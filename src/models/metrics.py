from __future__ import annotations

import math
from typing import Any

import numpy as np


def _as_arrays(y_true: Any, y_pred: Any) -> tuple[np.ndarray, np.ndarray]:
    truth = np.asarray(y_true, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    if truth.shape != pred.shape:
        raise ValueError("y_true and y_pred must have the same shape.")
    return truth, pred


def mae(y_true: Any, y_pred: Any) -> float:
    truth, pred = _as_arrays(y_true, y_pred)
    return float(np.mean(np.abs(truth - pred)))


def rmse(y_true: Any, y_pred: Any) -> float:
    truth, pred = _as_arrays(y_true, y_pred)
    return float(math.sqrt(np.mean(np.square(truth - pred))))


def smape(y_true: Any, y_pred: Any) -> float:
    truth, pred = _as_arrays(y_true, y_pred)
    denominator = np.abs(truth) + np.abs(pred)
    score = np.where(denominator == 0, 0.0, 2.0 * np.abs(pred - truth) / denominator)
    return float(np.mean(score))


def wape(y_true: Any, y_pred: Any) -> float:
    truth, pred = _as_arrays(y_true, y_pred)
    denominator = np.abs(truth).sum()
    if denominator == 0:
        return 0.0
    return float(np.abs(truth - pred).sum() / denominator)


def mase(y_true: Any, y_pred: Any, y_train: Any, seasonality: int = 1) -> float:
    truth, pred = _as_arrays(y_true, y_pred)
    train = np.asarray(y_train, dtype=float)
    if train.size <= seasonality:
        return float("nan")
    naive_errors = np.abs(train[seasonality:] - train[:-seasonality])
    scale = naive_errors.mean()
    if scale == 0:
        return 0.0
    return float(np.abs(truth - pred).mean() / scale)


def bias(y_true: Any, y_pred: Any) -> float:
    truth, pred = _as_arrays(y_true, y_pred)
    return float(np.mean(pred - truth))


def metric_bundle(y_true: Any, y_pred: Any, y_train: Any, seasonality: int = 1) -> dict[str, float]:
    return {
        "mae": mae(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "smape": smape(y_true, y_pred),
        "wape": wape(y_true, y_pred),
        "mase": mase(y_true, y_pred, y_train=y_train, seasonality=seasonality),
        "bias": bias(y_true, y_pred),
    }
