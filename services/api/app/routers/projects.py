from fastapi import APIRouter, Depends, HTTPException, Query

from services.api.app.dependencies import get_area_repository, get_project_repository
from services.api.app.models import ProjectCreate, ProjectResponse
from services.api.app.repositories.area_repository import AreaRepository
from services.api.app.repositories.project_repository import ProjectRepository

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    area_id: str | None = Query(default=None),
    repository: ProjectRepository = Depends(get_project_repository),
) -> list[ProjectResponse]:
    return repository.list(area_id=area_id)


@router.post("", response_model=ProjectResponse)
def create_project(
    payload: ProjectCreate,
    project_repository: ProjectRepository = Depends(get_project_repository),
    area_repository: AreaRepository = Depends(get_area_repository),
) -> ProjectResponse:
    if area_repository.get(payload.area_id) is None:
        raise HTTPException(status_code=404, detail="Area not found")
    return project_repository.create(payload)