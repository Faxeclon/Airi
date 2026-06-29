from __future__ import annotations

from services.api.app.models import Message, MessageRole
from services.api.app.storage.base import StorageService


class MessageRepository:
    def __init__(self, storage: StorageService) -> None:
        self._storage = storage

    def list(self) -> list[Message]:
        return [Message.model_validate(item) for item in self._storage.list_collection("messages")]

    def list_by_conversation(self, conversation_id: str) -> list[Message]:
        return [message for message in self.list() if message.conversation_id == conversation_id]

    def create(self, conversation_id: str, role: MessageRole, content: str) -> Message:
        message = Message(conversation_id=conversation_id, role=role, content=content)
        messages = self.list()
        messages.append(message)
        self._storage.replace_collection("messages", [item.model_dump(mode="json") for item in messages])
        return message