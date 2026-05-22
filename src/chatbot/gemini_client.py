from __future__ import annotations

import os
import logging
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependency is optional at runtime
    load_dotenv = None

MISSING_GEMINI_KEY_MESSAGE = (
    "Gemini API key is not configured. Copy .env.example to .env and set GEMINI_API_KEY."
)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOTENV_PATH = PROJECT_ROOT / ".env"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_GEMINI_FALLBACK_MODELS = ("gemini-flash-latest",)
GENERIC_GEMINI_ERROR_MESSAGE = (
    "Gemini could not generate a response. Check backend logs and GEMINI_API_KEY configuration."
)
logger = logging.getLogger(__name__)


class GeminiConfigurationError(RuntimeError):
    """Raised when local Gemini configuration is missing."""


class GeminiClientError(RuntimeError):
    """Raised when the Gemini SDK cannot produce a safe answer."""


def _load_local_env() -> None:
    if load_dotenv is not None:
        load_dotenv(dotenv_path=DOTENV_PATH)


def get_gemini_api_key() -> str:
    """Load the Gemini API key without logging or returning it through API responses."""

    _load_local_env()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise GeminiConfigurationError(MISSING_GEMINI_KEY_MESSAGE)
    return api_key


def get_gemini_model_names() -> list[str]:
    """Return configured Gemini model names without touching frontend env."""

    _load_local_env()
    primary = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    fallback_raw = os.getenv("GEMINI_FALLBACK_MODELS", "").strip()
    fallbacks = [item.strip() for item in fallback_raw.split(",") if item.strip()]
    if not fallbacks:
        fallbacks = list(DEFAULT_GEMINI_FALLBACK_MODELS)
    return list(dict.fromkeys([primary, *fallbacks]))


def is_gemini_configured() -> bool:
    try:
        return bool(get_gemini_api_key())
    except GeminiConfigurationError:
        return False


def _safe_exception_message(exc: Exception) -> str:
    message = str(exc).replace("\n", " ").strip()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        message = message.replace(api_key, "[REDACTED]")
    return message[:240] if message else exc.__class__.__name__


class GeminiClient:
    """Small wrapper around the Gemini SDK so tests can mock generation."""

    def __init__(self, *, model_name: str | None = None) -> None:
        self.model_name = model_name

    def generate(self, prompt: str) -> str:
        api_key = get_gemini_api_key()
        try:
            from google import genai
        except ImportError as exc:  # pragma: no cover - covered by dependency setup
            raise GeminiClientError("google-genai is not installed.") from exc

        client = genai.Client(api_key=api_key)
        last_error: Exception | None = None
        model_names = [self.model_name] if self.model_name else get_gemini_model_names()
        for model_name in model_names:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                break
            except Exception as exc:  # pragma: no cover - external service path
                last_error = exc
                logger.warning(
                    "Gemini generation failed: model=%s error_type=%s error=%s",
                    model_name,
                    exc.__class__.__name__,
                    _safe_exception_message(exc),
                )
        else:
            raise GeminiClientError(GENERIC_GEMINI_ERROR_MESSAGE) from last_error

        try:
            answer = getattr(response, "text", "") or ""
        except Exception as exc:  # pragma: no cover - defensive SDK path
            logger.warning(
                "Gemini response parsing failed: error_type=%s error=%s",
                exc.__class__.__name__,
                _safe_exception_message(exc),
            )
            raise GeminiClientError(GENERIC_GEMINI_ERROR_MESSAGE) from exc
        if not answer.strip():
            logger.warning("Gemini returned an empty response.")
            raise GeminiClientError("Gemini returned an empty response.")
        return answer.strip()
