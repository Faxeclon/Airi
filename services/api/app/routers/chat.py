from fastapi import APIRouter, Depends

from services.api.app.dependencies import get_chat_mock_service
from services.api.app.models import ChatMockRequest, ChatMockResponse
from services.api.app.services.chat_service import ChatMockService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/mock", response_model=ChatMockResponse)
def chat_mock(
    payload: ChatMockRequest,
    service: ChatMockService = Depends(get_chat_mock_service),
) -> ChatMockResponse:
    return service.respond(payload)