from services.api.app.models import Project, ProjectCreate


class ProjectRepository:
    def __init__(self, initial_projects: list[Project] | None = None) -> None:
        self._projects: dict[str, Project] = {project.id: project for project in initial_projects or []}

    def list(self, area_id: str | None = None) -> list[Project]:
        projects = list(self._projects.values())
        if area_id is None:
            return projects
        return [project for project in projects if project.area_id == area_id]

    def get(self, project_id: str | None) -> Project | None:
        if project_id is None:
            return None
        return self._projects.get(project_id)

    def create(self, payload: ProjectCreate) -> Project:
        project = Project(**payload.model_dump())
        self._projects[project.id] = project
        return project