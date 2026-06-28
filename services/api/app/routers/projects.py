from fastapi import APIRouter

from services.api.app.mock_store import projects
from services.api.app.models import Project, ProjectCreate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("")
def list_projects() -> list[Project]:
    return projects


@router.post("")
def create_project(payload: ProjectCreate) -> Project:
    project = Project(**payload.model_dump())
    projects.append(project)
    return project
