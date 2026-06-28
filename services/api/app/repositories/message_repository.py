from services.api.app.models import Message, MessageRole


class MessageRepository:
    def __init__(self) -> None:
        self._messages: list[Message] = []

    def list_by_conversation(self, conversation_id: str) -> list[Message]:
        return [message for message in self._messages if message.conversation_id == conversation_id]

    def create(self, conversation_id: str, role: MessageRole, content: str) -> Message:
        message = Message(conversation_id=conversation_id, role=role, content=content)
        self._messages.append(message)
        return message