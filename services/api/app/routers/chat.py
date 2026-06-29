from fastapi import APIRouter, Depends

from services.api.app.dependencies import get_chat_mock_service, get_chat_runtime_service
from services.api.app.models import (
    ChatMockRequest,
    ChatMockResponse,
    ChatRuntimeRequest,
    ChatRuntimeResponse,
)
from services.api.app.services.chat_runtime_service import ChatRuntimeService
from services.api.app.services.chat_service import ChatMockService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatRuntimeResponse)
async def chat(
    payload: ChatRuntimeRequest,
    service: ChatRuntimeService = Depends(get_chat_runtime_service),
) -> ChatRuntimeResponse:
    return await service.respond(payload)


@router.post("/mock", response_model=ChatMockResponse)
def chat_mock(
    payload: ChatMockRequest,
    service: ChatMockService = Depends(get_chat_mock_service),
) -> ChatMockResponse:
    return service.respond(payload)