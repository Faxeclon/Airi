from fastapi import APIRouter

from services.api.app.adapters.claude import ClaudeCodingProvider
from services.api.app.adapters.codex import CodexCodingProvider
from services.api.app.models import CodingRunRequest

router = APIRouter(prefix="/coding", tags=["coding"])


@router.post("/run/mock")
async def coding_run_mock(payload: CodingRunRequest) -> dict[str, object]:
    provider = ClaudeCodingProvider() if payload.provider == "claude" else CodexCodingProvider()
    response = await provider.code_edit(payload)
    return {
        "provider": response["provider"],
        "status": "requires_approval",
        "summary": response["content"],
        "commands": [],
        "mock": True,
    }
