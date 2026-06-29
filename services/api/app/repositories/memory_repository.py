from __future__ import annotations

from services.api.app.models import Memory, MemoryCreate
from services.api.app.storage.base import StorageService


class MemoryRepository:
    def __init__(self, storage: StorageService) -> None:
        self._storage = storage

    def list(self, area_id: str | None = None, project_id: str | None = None) -> list[Memory]:
        memories = [Memory.model_validate(item) for item in self._storage.list_collection("memories")]
        if project_id:
            memories = [memory for memory in memories if memory.project_id == project_id]
        if area_id:
            memories = [memory for memory in memories if memory.area_id == area_id]
        return sorted(memories, key=lambda memory: memory.created_at, reverse=True)

    def get(self, memory_id: str) -> Memory | None:
        return next((memory for memory in self.list() if memory.id == memory_id), None)

    def create(self, payload: MemoryCreate) -> Memory:
        memory = Memory(**payload.model_dump())
        memories = [Memory.model_validate(item) for item in self._storage.list_collection("memories")]
        memories.append(memory)
        self._storage.replace_collection("memories", [item.model_dump(mode="json") for item in memories])
        return memory

    def delete(self, memory_id: str) -> bool:
        memories = [Memory.model_validate(item) for item in self._storage.list_collection("memories")]
        next_memories = [memory for memory in memories if memory.id != memory_id]
        if len(next_memories) == len(memories):
            return False
        self._storage.replace_collection("memories", [item.model_dump(mode="json") for item in next_memories])
        return True