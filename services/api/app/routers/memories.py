from fastapi import APIRouter, Depends, HTTPException, Query, status

from services.api.app.dependencies import get_memory_service
from services.api.app.models import MemoryCreate, MemoryResponse
from services.api.app.services.memory_service import MemoryService

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("", response_model=list[MemoryResponse])
def list_memories(
    area_id: str | None = Query(default=None),
    project_id: str | None = Query(default=None),
    service: MemoryService = Depends(get_memory_service),
) -> list[MemoryResponse]:
    return service.list(area_id=area_id, project_id=project_id)


@router.post("", response_model=MemoryResponse)
def create_memory(
    payload: MemoryCreate,
    service: MemoryService = Depends(get_memory_service),
) -> MemoryResponse:
    if service.contains_secret(payload.content):
        raise HTTPException(status_code=400, detail="Secret-like content is not stored in memory.")
    return service.create(payload)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: str,
    service: MemoryService = Depends(get_memory_service),
) -> None:
    deleted = service.delete(memory_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memory not found")