from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency
    load_dotenv = None

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOTENV_PATH = PROJECT_ROOT / ".env"


def gemini_env_status() -> str:
    if load_dotenv is None:
        return (
            "python-dotenv is not installed. "
            "Run: python -m pip install python-dotenv"
        )

    load_dotenv(dotenv_path=DOTENV_PATH)
    if os.getenv("GEMINI_API_KEY", "").strip():
        return "GEMINI_API_KEY is configured"
    return "GEMINI_API_KEY is missing"


if __name__ == "__main__":
    print(gemini_env_status())
