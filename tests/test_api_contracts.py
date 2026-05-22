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


def test_forecast_summary_returns_selected_model_fields() -> None:
    response = client.get("/api/forecast/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["data"]["selected_model"] == "seasonal_naive_52"
    assert "baseline_metrics" in payload["data"]
    assert "ml_metrics" in payload["data"]


def test_category_trend_weekly_total_returns_meaningful_time_series() -> None:
    response = client.get("/api/categories/trend?aggregate=weekly_total&limit=52")
    assert response.status_code == 200
    payload = response.json()
    records = payload["data"]["records"]
    weeks = {record["week_start"] for record in records}

    assert payload["status"] == "success"
    assert len(records) > 10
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


def test_no_response_includes_pii_keys() -> None:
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
        assert response.status_code == 200
        _assert_no_pii(response.json())
