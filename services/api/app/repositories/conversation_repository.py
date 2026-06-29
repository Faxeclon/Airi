from __future__ import annotations

from services.api.app.models import Conversation
from services.api.app.storage.base import StorageService


class ConversationRepository:
    def __init__(self, storage: StorageService) -> None:
        self._storage = storage

    def list(self) -> list[Conversation]:
        return [Conversation.model_validate(item) for item in self._storage.list_collection("conversations")]

    def get(self, conversation_id: str | None) -> Conversation | None:
        if conversation_id is None:
            return None
        return next((conversation for conversation in self.list() if conversation.id == conversation_id), None)

    def get_or_create(
        self,
        conversation_id: str | None,
        area_id: str | None,
        project_id: str | None,
    ) -> Conversation:
        existing = self.get(conversation_id)
        if existing is not None:
            return existing

        conversation = Conversation(
            id=conversation_id or Conversation().id,
            area_id=area_id,
            project_id=project_id,
            title="Mock chat",
        )
        conversations = self.list()
        conversations.append(conversation)
        self._storage.replace_collection(
            "conversations",
            [item.model_dump(mode="json") for item in conversations],
        )
        return conversation