from services.api.app.models import Area, Project
from services.api.app.repositories.area_repository import AreaRepository
from services.api.app.repositories.conversation_repository import ConversationRepository
from services.api.app.repositories.message_repository import MessageRepository
from services.api.app.repositories.project_repository import ProjectRepository
from services.api.app.services.chat_service import ChatMockService
from services.api.app.services.intent_service import IntentService


seed_areas = [
    Area(id="area-work", name="Trabajo", color="#3b82f6"),
    Area(id="area-university", name="Universidad", color="#8b5cf6"),
    Area(id="area-personal", name="Personal", color="#10b981"),
    Area(id="area-personal-projects", name="Proyectos personales", color="#f59e0b"),
    Area(id="area-work-projects", name="Proyectos de trabajo", color="#0ea5e9"),
    Area(id="area-university-projects", name="Proyectos universidad", color="#a855f7"),
    Area(id="area-learning", name="Aprendizaje", color="#22c55e"),
    Area(id="area-ideas", name="Ideas sueltas", color="#ec4899"),
    Area(id="area-random", name="Random", color="#64748b"),
    Area(id="area-code", name="Codigo", color="#111827"),
]

seed_projects = [
    Project(id="project-airi", area_id="area-personal-projects", name="Airi"),
    Project(id="project-rumbi", area_id="area-personal-projects", name="Rumbi"),
    Project(id="project-newrest-dashboards", area_id="area-work", name="Newrest dashboards"),
    Project(id="project-power-apps-rrhh", area_id="area-work", name="Power Apps RRHH"),
    Project(id="project-thesis-food-scholarships", area_id="area-university", name="Tesis becas de alimentos"),
    Project(id="project-cursos-unac", area_id="area-university", name="Cursos UNAC"),
]

area_repository = AreaRepository(seed_areas)
project_repository = ProjectRepository(seed_projects)
conversation_repository = ConversationRepository()
message_repository = MessageRepository()
intent_service = IntentService()
chat_mock_service = ChatMockService(
    area_repository,
    project_repository,
    conversation_repository,
    message_repository,
    intent_service,
)


def get_area_repository() -> AreaRepository:
    return area_repository


def get_project_repository() -> ProjectRepository:
    return project_repository


def get_conversation_repository() -> ConversationRepository:
    return conversation_repository


def get_message_repository() -> MessageRepository:
    return message_repository


def get_intent_service() -> IntentService:
    return intent_service


def get_chat_mock_service() -> ChatMockService:
    return chat_mock_service