from __future__ import annotations

import json
from typing import Any

BUSINESS_CAVEATS_EN = [
    "Forecast output is weekly category/subcategory demand, not an exact SKU-level stock recommendation.",
    "Discount lift is descriptive association, not causal proof.",
    "Negative line_total transactions were excluded from forecasting because they likely represent returns, refunds, or corrections.",
    "Customer PII is not exposed.",
]


def detect_language(message: str, requested_language: str = "en") -> str:
    return "en"


def language_instruction(language: str) -> str:
    return "Answer in English. Use clear, business-friendly English."


def build_chat_prompt(
    *,
    message: str,
    language: str,
    tool_context: list[dict[str, Any]],
) -> str:
    caveats = BUSINESS_CAVEATS_EN
    context_json = json.dumps(tool_context, ensure_ascii=False, indent=2)
    caveat_json = json.dumps(caveats, ensure_ascii=False, indent=2)
    return f"""
You are a safe English-only business assistant for a fashion demand dashboard.

Rules:
- {language_instruction(language)}
- Use only the retrieved tool context below.
- Do not invent numbers, categories, products, dates, or model performance.
- Do not request raw files, SQL, customer records, names, emails, telephone numbers, dates of birth, secrets, tokens, or API keys.
- Do not expose customer PII.
- Mention source file names when useful.
- Include relevant caveats from the caveat list when the answer discusses forecasts, discounts, data cleaning, or privacy.
- If the retrieved context is not enough, say what is missing and suggest which dashboard section to check.

Required caveats:
{caveat_json}

Retrieved safe context:
{context_json}

User question:
{message}
""".strip()
