from __future__ import annotations

from services.api.app.models import Memory, MemoryCreate
from services.api.app.repositories.memory_repository import MemoryRepository

SECRET_MARKERS = ["api_key", "password", "token", "secret", ".env", "gemini_api_key"]
MEMORY_TRIGGERS = [
    "recuerda que",
    "guarda esto",
    "guarda esta idea",
    "esto es importante",
    "anota que",
    "ten en cuenta que",
]


class MemoryService:
    def __init__(self, repository: MemoryRepository) -> None:
        self._repository = repository

    def list(self, area_id: str | None = None, project_id: str | None = None) -> list[Memory]:
        return self._repository.list(area_id=area_id, project_id=project_id)

    def create(self, payload: MemoryCreate) -> Memory:
        return self._repository.create(payload)

    def delete(self, memory_id: str) -> bool:
        return self._repository.delete(memory_id)

    def detect_and_store_from_chat(
        self,
        message: str,
        area_id: str | None,
        project_id: str | None,
    ) -> tuple[Memory | None, bool]:
        normalized = message.lower()
        if not any(trigger in normalized for trigger in MEMORY_TRIGGERS):
            return None, False
        if self.contains_secret(message):
            return None, True

        content = self._clean_memory_content(message)
        memory_type = "idea" if "idea" in normalized else "note"
        importance = "high" if "importante" in normalized else "medium"
        memory = self.create(
            MemoryCreate(
                content=content,
                area_id=area_id,
                project_id=project_id,
                type=memory_type,
                importance=importance,
                tags=[],
                source="chat",
            )
        )
        return memory, False

    def relevant_for_context(self, area_id: str | None, project_id: str | None, limit: int = 3) -> list[Memory]:
        if project_id:
            project_memories = self._repository.list(project_id=project_id)
            if len(project_memories) >= limit:
                return project_memories[:limit]
            area_memories = [
                memory for memory in self._repository.list(area_id=area_id)
                if memory.project_id is None and memory.id not in {item.id for item in project_memories}
            ]
            return (project_memories + area_memories)[:limit]
        if area_id:
            return self._repository.list(area_id=area_id)[:limit]
        return self._repository.list()[:limit]

    def contains_secret(self, content: str) -> bool:
        normalized = content.lower()
        return any(marker in normalized for marker in SECRET_MARKERS)

    def _clean_memory_content(self, message: str) -> str:
        content = message.strip()
        lowered = content.lower()
        for trigger in MEMORY_TRIGGERS:
            index = lowered.find(trigger)
            if index >= 0:
                content = content[index + len(trigger):].strip(" :.-")
                break
        return content or message.strip()
