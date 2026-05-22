from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from scripts.check_gemini_env import gemini_env_status
from src.api.main import app
from src.chatbot.gemini_client import (
    GeminiConfigurationError,
    MISSING_GEMINI_KEY_MESSAGE,
    get_gemini_api_key,
)
from src.chatbot.safety import contains_forbidden_keys, find_forbidden_keys


def test_missing_gemini_api_key_behavior(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("src.chatbot.gemini_client.load_dotenv", None)

    with pytest.raises(GeminiConfigurationError) as exc_info:
        get_gemini_api_key()

    assert "Copy .env.example to .env and set GEMINI_API_KEY." in str(exc_info.value)


def test_check_function_does_not_reveal_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "super-secret-value")

    status = gemini_env_status()

    assert status == "GEMINI_API_KEY is configured"
    assert "super-secret-value" not in status


def test_safety_helpers_detect_forbidden_keys() -> None:
    payload = {
        "customer": {"email": "user@example.com"},
        "metadata": [{"token": "hidden"}, "telephone", {"safe": "ok"}],
    }

    found = find_forbidden_keys(payload)

    assert {"email", "token", "telephone"}.issubset(found)
    assert contains_forbidden_keys(payload) is True


def test_chat_route_returns_safe_missing_key_message(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingKeyGeminiClient:
        def generate(self, prompt: str) -> str:
            raise GeminiConfigurationError(MISSING_GEMINI_KEY_MESSAGE)

    monkeypatch.setattr("src.chatbot.router.GeminiClient", lambda: MissingKeyGeminiClient())
    client = TestClient(app)

    response = client.post("/api/chat", json={"message": "hello", "language": "en"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "gemini_chatbot"
    assert payload["data"]["answer"] == (
        "Gemini API key is not configured. Copy .env.example to .env and set GEMINI_API_KEY."
    )
    assert payload["data"]["sources"] == []
    assert payload["data"]["warnings"] == []
