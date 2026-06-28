from fastapi import APIRouter, Depends

from services.api.app.dependencies import get_intent_service
from services.api.app.models import IntentMockResponse, IntentRequest
from services.api.app.services.intent_service import IntentService

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/intent/mock", response_model=IntentMockResponse)
def classify_intent_mock(
    payload: IntentRequest,
    service: IntentService = Depends(get_intent_service),
) -> IntentMockResponse:
    return IntentMockResponse(intent=service.classify(payload.text), confidence=0.78)