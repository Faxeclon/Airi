from fastapi import APIRouter, Depends

from services.api.app.dependencies import get_gemini_runtime_provider
from services.api.app.adapters.gemini import GeminiRuntimeProvider

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("/status")
def providers_status(
    gemini: GeminiRuntimeProvider = Depends(get_gemini_runtime_provider),
) -> dict[str, object]:
    return {
        "mock": {"available": True},
        "gemini": gemini.status(),
        "codex": {"available": False},
        "claude": {"available": False},
    }