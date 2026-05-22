from __future__ import annotations

from fastapi import APIRouter

from src.api.dependencies import artifact_availability_summary, build_success_response

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, object]:
    return build_success_response(
        data={
            "api_status": "ok",
            "artifacts": artifact_availability_summary(),
        },
        source="health",
        language="en",
    )
