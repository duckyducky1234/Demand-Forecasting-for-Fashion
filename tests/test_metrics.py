from __future__ import annotations

from src.models.metrics import bias, mae, mase, metric_bundle, rmse, smape, wape


def test_metrics_return_expected_values() -> None:
    y_true = [10, 20, 30]
    y_pred = [12, 18, 33]
    y_train = [8, 9, 10, 11, 12]

    assert mae(y_true, y_pred) == 7 / 3
    assert round(rmse(y_true, y_pred), 6) == round((17 / 3) ** 0.5, 6)
    assert round(smape(y_true, y_pred), 6) == round(
        ((2 * 2 / 22) + (2 * 2 / 38) + (2 * 3 / 63)) / 3,
        6,
    )
    assert round(wape(y_true, y_pred), 6) == round(7 / 60, 6)
    assert mase(y_true, y_pred, y_train=y_train, seasonality=1) == (7 / 3) / 1
    assert bias(y_true, y_pred) == 1


def test_metric_bundle_contains_all_expected_metrics() -> None:
    bundle = metric_bundle([1, 2], [1, 3], y_train=[1, 2, 3], seasonality=1)
    assert set(bundle) == {"mae", "rmse", "smape", "wape", "mase", "bias"}
