from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app
from src.chatbot.gemini_client import (
    GENERIC_GEMINI_ERROR_MESSAGE,
    GeminiClientError,
    GeminiConfigurationError,
    MISSING_GEMINI_KEY_MESSAGE,
    get_gemini_api_key,
)
from src.chatbot.prompts import build_chat_prompt
from src.chatbot.router import generate_chatbot_answer, select_tool_names
from src.chatbot.safety import contains_forbidden_keys, find_forbidden_keys, sanitize_payload
from src.chatbot.tools import SAFE_TOOL_NAMES, get_business_summary, get_discount_lift, get_next_week_forecast


class MockGeminiClient:
    def __init__(self, answer: str = "Mocked business answer.") -> None:
        self.answer = answer
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if "routing agent" in prompt:
            if "next week" in prompt.lower() or "attention" in prompt.lower() or "chu y" in prompt.lower():
                return "get_demand_attention, get_next_week_forecast"
            return "get_business_summary"
        if "Evaluate the following" in prompt:
            return "PASS"
        return self.answer


class MissingKeyGeminiClient:
    def generate(self, prompt: str) -> str:
        if "routing agent" in prompt:
            raise GeminiConfigurationError(MISSING_GEMINI_KEY_MESSAGE)
        raise GeminiConfigurationError(MISSING_GEMINI_KEY_MESSAGE)


class FailingGeminiClient:
    def generate(self, prompt: str) -> str:
        if "routing agent" in prompt:
            return "get_demand_attention, get_next_week_forecast"
        raise GeminiClientError(GENERIC_GEMINI_ERROR_MESSAGE)


def _assert_no_forbidden_keys(payload) -> None:
    assert find_forbidden_keys(payload) == set()


def test_safe_tool_names_are_predefined_only() -> None:
    assert set(SAFE_TOOL_NAMES) == {
        "get_kpis",
        "get_category_growth",
        "get_discount_lift",
        "get_price_summary",
        "get_forecast_summary",
        "get_next_week_forecast",
        "get_demand_attention",
        "get_business_summary",
    }


def test_safe_tool_outputs_do_not_include_pii_keys() -> None:
    outputs = [
        get_business_summary().to_context(),
        get_discount_lift().to_context(),
        get_next_week_forecast().to_context(),
    ]
    _assert_no_forbidden_keys(outputs)


def test_sanitize_payload_removes_forbidden_keys() -> None:
    payload = {
        "email": "user@example.com",
        "safe": [{"telephone": "123"}, {"category": "feminine"}],
        "token": "hidden",
    }
    sanitized = sanitize_payload(payload)

    assert contains_forbidden_keys(payload)
    assert not contains_forbidden_keys(sanitized)
    assert sanitized == {"safe": [{}, {"category": "feminine"}]}


def test_missing_api_key_is_graceful_without_secret(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("src.chatbot.gemini_client.load_dotenv", None)

    try:
        get_gemini_api_key()
    except GeminiConfigurationError as exc:
        message = str(exc)
    else:  # pragma: no cover - defensive
        message = ""

    assert message == MISSING_GEMINI_KEY_MESSAGE
    assert "super-secret" not in message


def test_chatbot_returns_missing_key_message_without_traceback() -> None:
    result = generate_chatbot_answer(
        message="What should I watch next week?",
        language="en",
        gemini_client=MissingKeyGeminiClient(),
    )

    assert result.answer == MISSING_GEMINI_KEY_MESSAGE
    assert result.sources == []
    assert result.warnings == []


def test_chatbot_prompt_and_routing_are_english_only() -> None:
    mock = MockGeminiClient()
    non_english_tools = select_tool_names("Du bao tuan toi nhom nao can chu y?", client=mock)
    en_tools = select_tool_names("Which categories need attention next week?", client=mock)
    non_english_prompt = build_chat_prompt(message="Forecast next week?", language="fr", tool_context=[])
    en_prompt = build_chat_prompt(message="Forecast next week?", language="en", tool_context=[])

    assert "get_business_summary" in non_english_tools
    assert "get_demand_attention" in en_tools
    assert "Answer in English" in non_english_prompt
    assert "Answer in English" in en_prompt


def test_generate_chatbot_answer_uses_mocked_gemini_only() -> None:
    mock = MockGeminiClient("Use next-week forecast planning context.")

    result = generate_chatbot_answer(
        message="What should I watch next week?",
        language="en",
        gemini_client=mock,
    )

    assert result.answer == "Use next-week forecast planning context."
    assert mock.prompts
    assert "next_week_forecast_category_weekly.csv" in result.sources
    assert "Forecast output is weekly category/subcategory demand" in " ".join(result.warnings)


def test_generate_chatbot_answer_handles_gemini_exception_gracefully() -> None:
    result = generate_chatbot_answer(
        message="What should I watch next week?",
        language="en",
        gemini_client=FailingGeminiClient(),
    )

    assert result.answer == GENERIC_GEMINI_ERROR_MESSAGE
    assert "next_week_forecast_category_weekly.csv" in result.sources
    assert result.warnings
    assert "Traceback" not in result.answer


def test_post_chat_response_shape(monkeypatch) -> None:
    mock = MockGeminiClient("Mock API answer.")
    monkeypatch.setattr("src.chatbot.router.GeminiClient", lambda: mock)
    client = TestClient(app)

    response = client.post("/api/chat", json={"message": "hello", "language": "fr"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["language"] == "en"
    assert payload["source"] == "gemini_chatbot"
    assert "generated_at" in payload
    assert payload["data"]["answer"] == "Mock API answer."
    assert isinstance(payload["data"]["sources"], list)
    assert isinstance(payload["data"]["warnings"], list)
