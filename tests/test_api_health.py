from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_health_returns_200_and_common_shape() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert "generated_at" in payload
    assert payload["source"] == "health"
    assert "artifacts" in payload["data"]
