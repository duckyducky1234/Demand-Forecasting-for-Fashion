from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

FORBIDDEN_PII_KEYS = {"name", "email", "telephone", "date_of_birth"}
FORBIDDEN_SECRET_KEYS = {"api_key", "gemini_api_key", "token", "password", "secret"}
FORBIDDEN_KEYS = FORBIDDEN_PII_KEYS | FORBIDDEN_SECRET_KEYS


def _normalized_key(key: Any) -> str:
    return str(key).strip().lower()


def find_forbidden_keys(payload: Any) -> set[str]:
    found: set[str] = set()

    def visit(value: Any) -> None:
        if isinstance(value, Mapping):
            for key, nested in value.items():
                normalized = _normalized_key(key)
                if normalized in FORBIDDEN_KEYS:
                    found.add(normalized)
                visit(nested)
            return

        if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            for item in value:
                visit(item)
            return

        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in FORBIDDEN_KEYS:
                found.add(normalized)

    visit(payload)
    return found


def contains_forbidden_keys(payload: Any) -> bool:
    return bool(find_forbidden_keys(payload))


def sanitize_payload(payload: Any) -> Any:
    if isinstance(payload, Mapping):
        return {
            key: sanitize_payload(value)
            for key, value in payload.items()
            if _normalized_key(key) not in FORBIDDEN_KEYS
        }
    if isinstance(payload, list):
        return [sanitize_payload(item) for item in payload]
    if isinstance(payload, tuple):
        return [sanitize_payload(item) for item in payload]
    return payload
