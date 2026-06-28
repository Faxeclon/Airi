from services.api.app.models import ChatMockRequest, ChatMockResponse
from services.api.app.repositories.area_repository import AreaRepository
from services.api.app.repositories.conversation_repository import ConversationRepository
from services.api.app.repositories.message_repository import MessageRepository
from services.api.app.repositories.project_repository import ProjectRepository
from services.api.app.services.intent_service import IntentService


class ChatMockService:
    def __init__(
        self,
        area_repository: AreaRepository,
        project_repository: ProjectRepository,
        conversation_repository: ConversationRepository,
        message_repository: MessageRepository,
        intent_service: IntentService,
    ) -> None:
        self._areas = area_repository
        self._projects = project_repository
        self._conversations = conversation_repository
        self._messages = message_repository
        self._intent = intent_service

    def respond(self, payload: ChatMockRequest) -> ChatMockResponse:
        area = self._areas.get(payload.area_id)
        project = self._projects.get(payload.project_id)
        intent = self._intent.classify(payload.message)
        conversation = self._conversations.get_or_create(
            payload.conversation_id,
            payload.area_id,
            payload.project_id,
        )

        area_name = area.name if area else "Sin area"
        project_name = project.name if project else "Sin proyecto"
        reply = (
            f"Entendido. Area: {area_name}. "
            f"Proyecto: {project_name}. "
            f"Intencion probable: {intent}."
        )

        self._messages.create(conversation.id, "user", payload.message)
        self._messages.create(conversation.id, "assistant", reply)

        return ChatMockResponse(
            reply=reply,
            intent=intent,
            area_id=area.id if area else payload.area_id,
            area_name=area.name if area else None,
            project_id=project.id if project else payload.project_id,
            project_name=project.name if project else None,
            conversation_id=conversation.id,
        )