from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class APIResponse(BaseModel):
    status: Literal["success"] = "success"
    language: Literal["en"] = "en"
    generated_at: str
    source: str
    data: Any


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    message: str
    source: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    language: str = Field("en", description="Legacy field accepted for compatibility; responses are English-only.")


class ChatResponse(BaseModel):
    status: Literal["success"] = "success"
    language: Literal["en"] = "en"
    generated_at: str
    source: str
    data: dict[str, Any]
