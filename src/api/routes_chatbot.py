from __future__ import annotations

from fastapi import APIRouter

from src.api.dependencies import build_success_response
from src.api.schemas import ChatRequest
from src.chatbot.router import generate_chatbot_answer

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def post_chat(request: ChatRequest):
    result = generate_chatbot_answer(message=request.message, language="en")
    return build_success_response(
        data={
            "answer": result.answer,
            "sources": result.sources,
            "warnings": result.warnings,
        },
        source="gemini_chatbot",
        language="en",
    )
