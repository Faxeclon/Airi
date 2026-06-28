from services.api.app.models import Area, Project

areas: list[Area] = [
    Area(id="area-life", name="Vida", color="#4f8cff"),
    Area(id="area-work", name="Trabajo", color="#42b883"),
]

projects: list[Project] = [
    Project(id="project-airi", area_id="area-work", name="Airi"),
]
