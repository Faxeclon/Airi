from services.api.app.models import Conversation


class ConversationRepository:
    def __init__(self) -> None:
        self._conversations: dict[str, Conversation] = {}

    def get(self, conversation_id: str | None) -> Conversation | None:
        if conversation_id is None:
            return None
        return self._conversations.get(conversation_id)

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
        self._conversations[conversation.id] = conversation
        return conversation