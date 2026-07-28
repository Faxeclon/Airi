import os
from pathlib import Path

from dotenv import load_dotenv

from services.api.app.adapters.gemini import GeminiRuntimeProvider
from services.api.app.adapters.ollama import OllamaRuntimeProvider
from services.api.app.actions.action_router import ActionRouter
from services.api.app.repositories.area_repository import AreaRepository
from services.api.app.repositories.conversation_repository import ConversationRepository
from services.api.app.repositories.memory_repository import MemoryRepository
from services.api.app.repositories.message_repository import MessageRepository
from services.api.app.repositories.project_repository import ProjectRepository
from services.api.app.services.chat_runtime_service import ChatRuntimeService
from services.api.app.services.chat_service import ChatMockService
from services.api.app.services.intent_service import IntentService
from services.api.app.services.memory_service import MemoryService
from services.api.app.storage.base import StorageService
from services.api.app.storage.json_file_storage import JsonFileStorage
from services.api.app.storage.seed import build_seed_data


ROOT_DIR = Path(__file__).resolve().parents[1]


def find_repo_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / "package.json").exists() and (candidate / "services").exists():
            return candidate
    return start.parents[1]


REPO_ROOT = find_repo_root(ROOT_DIR)
load_dotenv(REPO_ROOT / ".env")

DATA_DIR = ROOT_DIR / "data"
DEV_STORE_PATH = DATA_DIR / "airi-dev-store.json"

storage_mode = os.getenv("AIRI_STORAGE_MODE", "json").lower()
if storage_mode != "json":
    # TODO: Add SupabaseStorage when Supabase is enabled.
    raise RuntimeError(f"Unsupported AIRI_STORAGE_MODE: {storage_mode}")

storage_service: StorageService = JsonFileStorage(DEV_STORE_PATH, build_seed_data())
area_repository = AreaRepository(storage_service)
project_repository = ProjectRepository(storage_service)
conversation_repository = ConversationRepository(storage_service)
message_repository = MessageRepository(storage_service)
memory_repository = MemoryRepository(storage_service)
intent_service = IntentService()
memory_service = MemoryService(memory_repository)
gemini_runtime_provider = GeminiRuntimeProvider()
ollama_runtime_provider = OllamaRuntimeProvider()
action_router = ActionRouter(ollama_runtime_provider)
chat_mock_service = ChatMockService(
    area_repository,
    project_repository,
    conversation_repository,
    message_repository,
    intent_service,
)
chat_runtime_service = ChatRuntimeService(
    area_repository,
    project_repository,
    conversation_repository,
    message_repository,
    intent_service,
    memory_service,
    gemini_runtime_provider,
    ollama_runtime_provider,
    action_router,
)


def get_storage_service() -> StorageService:
    return storage_service


def get_area_repository() -> AreaRepository:
    return area_repository


def get_project_repository() -> ProjectRepository:
    return project_repository


def get_conversation_repository() -> ConversationRepository:
    return conversation_repository


def get_message_repository() -> MessageRepository:
    return message_repository


def get_memory_repository() -> MemoryRepository:
    return memory_repository


def get_intent_service() -> IntentService:
    return intent_service


def get_memory_service() -> MemoryService:
    return memory_service


def get_chat_mock_service() -> ChatMockService:
    return chat_mock_service


def get_chat_runtime_service() -> ChatRuntimeService:
    return chat_runtime_service


def get_gemini_runtime_provider() -> GeminiRuntimeProvider:
    return gemini_runtime_provider

def get_ollama_runtime_provider() -> OllamaRuntimeProvider:
    return ollama_runtime_provider
