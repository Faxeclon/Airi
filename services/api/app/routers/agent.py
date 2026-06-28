from fastapi import APIRouter

from services.api.app.adapters.gemini import GeminiRuntimeProvider
from services.api.app.models import IntentRequest

router = APIRouter(prefix="/agent", tags=["agent"])
runtime = GeminiRuntimeProvider()


@router.post("/intent/mock")
async def classify_intent_mock(payload: IntentRequest) -> dict[str, object]:
    response = await runtime.classify_intent(payload.text)
    return {
        "provider": response["provider"],
        "intent": response["content"],
        "confidence": 0.72,
        "mock": True,
    }
