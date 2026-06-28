from fastapi import APIRouter

from services.api.app.adapters.gemini import GeminiRuntimeProvider
from services.api.app.models import ChatRequest

router = APIRouter(prefix="/chat", tags=["chat"])
runtime = GeminiRuntimeProvider()


@router.post("/mock")
async def chat_mock(payload: ChatRequest) -> dict[str, object]:
    response = await runtime.chat(payload)
    return {
        "provider": response["provider"],
        "message": {"role": "assistant", "content": response["content"]},
        "used_memory_ids": response["metadata"].get("used_memory_ids", []),
    }
