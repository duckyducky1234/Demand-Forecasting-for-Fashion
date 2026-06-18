from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from src.api.dependencies import ArtifactMissingError
from src.chatbot.gemini_client import (
    MISSING_GEMINI_KEY_MESSAGE,
    GeminiClient,
    GeminiClientError,
    GeminiConfigurationError,
)
from src.chatbot.prompts import BUSINESS_CAVEATS_EN, build_chat_prompt, detect_language
from src.chatbot.safety import contains_forbidden_keys, sanitize_payload
from src.chatbot.tools import SAFE_TOOLS, ToolResult

DEFAULT_CHAT_TOOLS = ("get_business_summary", "get_kpis")
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatbotResult:
    answer: str
    sources: list[str]
    warnings: list[str]


def _message_has_any(message: str, keywords: tuple[str, ...]) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in keywords)


def select_tool_names(message: str, client: GeminiClient | None = None) -> list[str]:
    if client is None:
        client = GeminiClient()
        
    plan_prompt = f"""
    You are a routing agent for a fashion demand dashboard.
    Given the user query, select the relevant tools to use from the following list:
    - get_kpis
    - get_category_growth
    - get_discount_lift
    - get_price_summary
    - get_forecast_summary
    - get_next_week_forecast
    - get_demand_attention
    - get_business_summary
    
    Output ONLY a comma-separated list of tool names.
    User Query: {message}
    """
    
    try:
        routing_response = client.generate(plan_prompt)
        selected = [t.strip() for t in routing_response.split(",") if t.strip() in SAFE_TOOLS]
    except Exception as e:
        logger.warning(f"Routing failed, falling back to default tools: {e}")
        selected = []
        
    if not selected:
        selected.extend(DEFAULT_CHAT_TOOLS)
    if "get_business_summary" not in selected:
        selected.append("get_business_summary")
        
    return list(dict.fromkeys(selected))


def _run_tools(message: str, language: str, client: GeminiClient | None = None) -> list[ToolResult]:
    results: list[ToolResult] = []
    for tool_name in select_tool_names(message, client=client):
        tool = SAFE_TOOLS[tool_name]
        results.append(tool(language=language))
    return results


def _collect_sources(results: list[ToolResult]) -> list[str]:
    sources: list[str] = []
    for result in results:
        sources.extend(source.strip() for source in result.source.split(","))
    return sorted(set(source for source in sources if source))


def _collect_warnings(results: list[ToolResult], language: str) -> list[str]:
    warnings: list[str] = []
    for result in results:
        warnings.extend(result.warnings)
    warnings.extend(BUSINESS_CAVEATS_EN)
    return list(dict.fromkeys(warnings))


def build_missing_key_result(language: str) -> ChatbotResult:
    return ChatbotResult(answer=MISSING_GEMINI_KEY_MESSAGE, sources=[], warnings=[])


def generate_chatbot_answer(
    *,
    message: str,
    language: str = "en",
    gemini_client: GeminiClient | None = None,
) -> ChatbotResult:
    response_language = detect_language(message, language)
    client = gemini_client or GeminiClient()
    try:
        tool_results = _run_tools(message, response_language, client=client)
    except ArtifactMissingError as exc:
        return ChatbotResult(answer=exc.hint, sources=[exc.source], warnings=[])

    context = [result.to_context() for result in tool_results]
    context = sanitize_payload(context)
    if contains_forbidden_keys(context):
        return ChatbotResult(
            answer="The retrieved context was blocked because it may contain restricted fields.",
            sources=[],
            warnings=["Restricted fields were blocked before calling Gemini."],
        )

    prompt = build_chat_prompt(message=message, language=response_language, tool_context=context)
    try:
        answer = client.generate(prompt)
        
        # Self-Reflection / Critique Loop
        import json
        critique_prompt = f"""
        Evaluate the following draft answer against the context.
        Context: {json.dumps(context, ensure_ascii=False)}
        Draft Answer: {answer}
        
        Does the draft answer hallucinate any facts not present in the context?
        If it hallucinates or is factually wrong, output FAIL. Otherwise output PASS.
        """
        critique = client.generate(critique_prompt)
        if "FAIL" in critique.upper():
            logger.warning("Self-Reflection failed: Hallucination detected. Regenerating answer.")
            safe_prompt = prompt + "\n\nCRITICAL: Your previous draft hallucinated. Stick STRICTLY to the provided context and facts."
            answer = client.generate(safe_prompt)
            
    except GeminiConfigurationError:
        logger.warning("Gemini configuration is missing.")
        return build_missing_key_result(response_language)
    except GeminiClientError as exc:
        logger.warning(
            "Chatbot Gemini error: error_type=%s error=%s",
            exc.__class__.__name__,
            str(exc)[:240],
        )
        return ChatbotResult(
            answer=str(exc),
            sources=_collect_sources(tool_results),
            warnings=_collect_warnings(tool_results, response_language),
        )

    safe_answer: Any = sanitize_payload(answer)
    return ChatbotResult(
        answer=str(safe_answer),
        sources=_collect_sources(tool_results),
        warnings=_collect_warnings(tool_results, response_language),
    )
