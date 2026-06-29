from __future__ import annotations

from services.api.app.models import Project, ProjectCreate
from services.api.app.storage.base import StorageService


class ProjectRepository:
    def __init__(self, storage: StorageService) -> None:
        self._storage = storage

    def list(self, area_id: str | None = None) -> list[Project]:
        projects = [Project.model_validate(item) for item in self._storage.list_collection("projects")]
        if area_id is None:
            return projects
        return [project for project in projects if project.area_id == area_id]

    def get(self, project_id: str | None) -> Project | None:
        if project_id is None:
            return None
        return next((project for project in self.list() if project.id == project_id), None)

    def create(self, payload: ProjectCreate) -> Project:
        project = Project(**payload.model_dump())
        projects = self.list()
        projects.append(project)
        self._storage.replace_collection("projects", [item.model_dump(mode="json") for item in projects])
        return project