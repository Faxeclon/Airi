from services.api.app.models import Area, Project
from services.api.app.storage.base import StoreData


def build_seed_data() -> StoreData:
    areas = [
        Area(id="area-work", name="Trabajo", color="#3b82f6"),
        Area(id="area-university", name="Universidad", color="#8b5cf6"),
        Area(id="area-personal", name="Personal", color="#10b981"),
        Area(id="area-personal-projects", name="Proyectos personales", color="#f59e0b"),
        Area(id="area-work-projects", name="Proyectos de trabajo", color="#0ea5e9"),
        Area(id="area-university-projects", name="Proyectos universidad", color="#a855f7"),
        Area(id="area-learning", name="Aprendizaje", color="#22c55e"),
        Area(id="area-ideas", name="Ideas sueltas", color="#ec4899"),
        Area(id="area-random", name="Random", color="#64748b"),
        Area(id="area-code", name="Código", color="#111827"),
    ]
    projects = [
        Project(id="project-airi", area_id="area-personal-projects", name="Airi"),
        Project(id="project-rumbi", area_id="area-personal-projects", name="Rumbi"),
        Project(id="project-newrest-dashboards", area_id="area-work", name="Newrest dashboards"),
        Project(id="project-power-apps-rrhh", area_id="area-work", name="Power Apps RRHH"),
        Project(id="project-thesis-food-scholarships", area_id="area-university", name="Tesis becas de alimentos"),
        Project(id="project-cursos-unac", area_id="area-university", name="Cursos UNAC"),
    ]
    return {
        "areas": [area.model_dump(mode="json") for area in areas],
        "projects": [project.model_dump(mode="json") for project in projects],
        "conversations": [],
        "messages": [],
        "memories": [],
        "tasks": [],
        "avatar_states": [],
    }
