from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.api import dependencies
from src.api.main import app
from src.api import routes_insights

client = TestClient(app)


def _assert_no_pii(obj) -> None:
    forbidden = {"email", "telephone", "date_of_birth"}
    if isinstance(obj, dict):
        assert forbidden.isdisjoint(obj.keys())
        for value in obj.values():
            _assert_no_pii(value)
    elif isinstance(obj, list):
        for item in obj:
            _assert_no_pii(item)


def test_forecast_summary_returns_selected_model_fields(monkeypatch, tmp_path: Path) -> None:
    fake_metrics = tmp_path / "reports" / "metrics"
    fake_models = tmp_path / "models" / "artifacts"
    fake_metrics.mkdir(parents=True, exist_ok=True)
    fake_models.mkdir(parents=True, exist_ok=True)
    
    import json
    (fake_metrics / "baseline_metrics.json").write_text(json.dumps({}))
    (fake_metrics / "model_metrics.json").write_text(json.dumps({}))
    (fake_models / "category_demand_forecast_metadata.json").write_text(json.dumps({
        "selected_model_name": "seasonal_naive_52",
        "selected_model_type": "baseline",
        "selection_reason": "test"
    }))
    
    from src.api import routes_forecast
    monkeypatch.setattr(dependencies, "REPORTS_METRICS_DIR", fake_metrics)
    monkeypatch.setattr(dependencies, "MODELS_ARTIFACTS_DIR", fake_models)
    monkeypatch.setattr(routes_forecast, "REPORTS_METRICS_DIR", fake_metrics)
    monkeypatch.setattr(routes_forecast, "MODELS_ARTIFACTS_DIR", fake_models)
    dependencies.clear_caches()
    
    response = client.get("/api/forecast/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["data"]["selected_model"] == "seasonal_naive_52"
    assert "baseline_metrics" in payload["data"]
    assert "ml_metrics" in payload["data"]


def test_category_trend_weekly_total_returns_meaningful_time_series(monkeypatch, tmp_path: Path) -> None:
    fake_marts = tmp_path / "data" / "marts"
    fake_marts.mkdir(parents=True, exist_ok=True)
    import pandas as pd
    
    dates = pd.date_range("2026-01-01", periods=12, freq="W")
    fake_df = pd.DataFrame({
        "week_start": dates,
        "quantity": [10] * 12,
        "revenue": [100.0] * 12,
        "transaction_count": [1] * 12,
        "unique_stores": [1] * 12,
        "unique_products": [1] * 12,
        "gross_margin_estimate": [10.0] * 12
    })
    fake_df.to_parquet(fake_marts / "weekly_category_demand.parquet", index=False)
    
    from src.api import routes_categories
    monkeypatch.setattr(dependencies, "MARTS_DIR", fake_marts)
    monkeypatch.setattr(routes_categories, "MARTS_DIR", fake_marts)
    dependencies.clear_caches()
    
    response = client.get("/api/categories/trend?aggregate=weekly_total&limit=52")
    assert response.status_code == 200
    payload = response.json()
    records = payload["data"]["records"]
    weeks = {record["week_start"] for record in records}

    assert payload["status"] == "success"
    assert len(records) == 12
    assert len(weeks) == len(records)
    assert {"week_start", "quantity", "revenue"}.issubset(records[0])


def test_attention_endpoint_uses_planning_language() -> None:
    response = client.get("/api/attention/demand?limit=3")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert "planning" in payload["data"]["planning_note"].lower()
    serialized = str(payload).lower()
    assert "inventory recommendation" in serialized
    assert "restock command" not in serialized


def test_chat_returns_gemini_contract(monkeypatch) -> None:
    class MockGeminiClient:
        def generate(self, prompt: str) -> str:
            return "Mocked chatbot answer."

    monkeypatch.setattr("src.chatbot.router.GeminiClient", lambda: MockGeminiClient())

    response = client.post("/api/chat", json={"message": "hello", "language": "en"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["source"] == "gemini_chatbot"
    assert payload["data"]["answer"] == "Mocked chatbot answer."
    assert isinstance(payload["data"]["sources"], list)
    assert isinstance(payload["data"]["warnings"], list)


def test_missing_artifact_handling_works(monkeypatch, tmp_path: Path) -> None:
    fake_reports = tmp_path / "reports" / "tables"
    fake_reports.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(dependencies, "REPORTS_TABLES_DIR", fake_reports)
    monkeypatch.setattr(routes_insights, "REPORTS_TABLES_DIR", fake_reports)
    dependencies.clear_caches()
    response = client.get("/api/attention/demand")
    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "error"
    assert "Required artifact is missing" in payload["message"]
    dependencies.clear_caches()


def test_no_response_includes_pii_keys(monkeypatch) -> None:
    import pandas as pd
    import json
    
    df_mock = pd.DataFrame({
        "category": ["A"], 
        "sub_category": ["B"],
        "quantity": [1], 
        "week_start": [pd.Timestamp("2026-01-01")],
        "total_revenue": [100.0],
        "total_quantity": [10],
        "total_orders": [5],
        "average_order_value": [20.0],
        "discount_rate": [0.1],
        "gross_margin_estimate": [10.0],
        "top_category": ["A"],
        "top_subcategory": ["B"],
        "date_range": [{"min_date": "2026-01-01", "max_date": "2026-01-31"}],
        "revenue": [100.0],
        "orders": [5],
        "avg_order_value": [20.0],
        "top_sub_category": ["B"],
        "avg_unit_price": [10.0],
        "gross_margin_rate_estimate": [0.1],
        "price_tier_label": ["premium"],
        "avg_discount": [5.0],
        "transaction_count": [1],
        "unique_stores": [1],
        "unique_products": [1],
        "forecast_quantity": [10.0],
        "forecast_revenue": [100.0],
        "actual_quantity": [10.0],
        "actual_revenue": [100.0],
        "mae": [1.0],
        "smape": [0.1],
        "wape": [0.1],
        "attention_score": [10.0],
        "attention_reason": ["High risk"],
        "stockout_risk_pct": [0.5],
        "selected_model": ["A"],
        "selected_model_type": ["B"],
        "selected_model_reason": ["C"],
        "planning_note": ["Planning note"]
    })
    
    def mock_csv_read(path_str, *args, **kwargs):
        import pandas as pd
        if "category_growth" in str(path_str):
            return pd.DataFrame({
                "category": ["A"], "sub_category": ["B"],
                "wow_quantity_growth_pct": [0.1],
                "trend_label": ["growing"]
            })
        if "price_summary" in str(path_str):
            return pd.DataFrame({
                "category": ["A"], "sub_category": ["B"],
                "revenue": [100.0], "quantity": [10],
                "avg_unit_price": [10.0],
                "gross_margin_estimate": [10.0],
                "gross_margin_rate_estimate": [0.1],
                "price_tier_label": ["premium"],
                "avg_discount": [5.0], "discount_rate": [0.1]
            })
        if "discount_lift" in str(path_str):
            return pd.DataFrame({
                "category": ["A"], "sub_category": ["B"],
                "avg_discount": [5.0], "discount_rate": [0.1],
                "lift_quantity_pct": [0.5],
                "lift_revenue_pct": [0.5]
            })
        return df_mock

    monkeypatch.setattr(pd, "read_csv", mock_csv_read)
    monkeypatch.setattr(pd, "read_parquet", lambda *args, **kwargs: df_mock)
    
    import pathlib
    monkeypatch.setattr(pathlib.Path, "read_text", lambda *args, **kwargs: '{"planning_note": "planning"}')
    monkeypatch.setattr(dependencies, "artifact_exists", lambda p: True)
    dependencies.clear_caches()
    
    endpoints = [
        "/health",
        "/api/kpis",
        "/api/categories/performance?limit=2",
        "/api/categories/trend?limit=2",
        "/api/discounts/lift?limit=2",
        "/api/prices/summary?limit=2",
        "/api/forecast/summary",
        "/api/forecast/next-week?limit=2",
        "/api/forecast/backtest?limit=2",
        "/api/insights/business-summary",
        "/api/attention/demand?limit=2",
    ]
    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 200, f"Endpoint {endpoint} failed with {response.status_code}"
        _assert_no_pii(response.json())
