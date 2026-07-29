from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


ProjectStatus = Literal["active", "paused", "archived"]
MessageRole = Literal["system", "user", "assistant", "tool"]
IntentName = Literal["task", "coding", "idea", "organize", "chat"]
ChatProvider = Literal["auto", "mock", "gemini", "ollama", "local", "ollama_reasoning", "codex", "claude"]
AvatarFinalState = Literal["success", "warning", "error"]
MemoryType = Literal["preference", "project_fact", "decision", "idea", "task_context", "note"]
MemoryImportance = Literal["low", "medium", "high"]
MemorySource = Literal["chat", "manual", "system"]


class Area(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    color: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AreaCreate(BaseModel):
    name: str
    color: str | None = None


class AreaResponse(BaseModel):
    id: str
    name: str
    color: str | None = None
    created_at: datetime


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    area_id: str
    name: str
    status: ProjectStatus = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProjectCreate(BaseModel):
    area_id: str
    name: str
    status: ProjectStatus = "active"


class ProjectResponse(BaseModel):
    id: str
    area_id: str
    name: str
    status: ProjectStatus
    created_at: datetime


class Conversation(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    area_id: str | None = None
    project_id: str | None = None
    title: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Memory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    area_id: str | None = None
    project_id: str | None = None
    type: MemoryType = "note"
    content: str
    importance: MemoryImportance = "medium"
    tags: list[str] = Field(default_factory=list)
    source: MemorySource = "manual"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime | None = None


class MemoryCreate(BaseModel):
    content: str
    area_id: str | None = None
    project_id: str | None = None
    type: MemoryType = "note"
    importance: MemoryImportance = "medium"
    tags: list[str] = Field(default_factory=list)
    source: MemorySource = "manual"


class MemoryResponse(BaseModel):
    id: str
    area_id: str | None = None
    project_id: str | None = None
    type: MemoryType
    content: str
    importance: MemoryImportance
    tags: list[str]
    source: MemorySource
    created_at: datetime
    updated_at: datetime | None = None


class ChatMessage(BaseModel):
    role: MessageRole
    content: str


class ChatMockRequest(BaseModel):
    message: str
    area_id: str | None = None
    project_id: str | None = None
    conversation_id: str | None = None


class ChatMockResponse(BaseModel):
    provider: str = "airi-chat-mock"
    reply: str
    intent: IntentName
    area_id: str | None = None
    area_name: str | None = None
    project_id: str | None = None
    project_name: str | None = None
    conversation_id: str


class ChatRuntimeRequest(BaseModel):
    message: str
    area_id: str | None = None
    project_id: str | None = None
    conversation_id: str | None = None
    provider: ChatProvider = "auto"
    gaming_mode: bool = False


class ActionEvent(BaseModel):
    id: str
    timestamp: str
    type: Literal["open_app", "close_app", "focus_app", "search", "media_control", "blocked", "confirmation", "cancelled", "error"]
    label: str
    description: str
    status: Literal["success", "warning", "error", "pending", "blocked"]
    source: Literal["local_action", "web_search_action", "media_control_action"]


class ChatRuntimeResponse(BaseModel):
    reply: str
    conversation_id: str
    provider_used: str
    intent: IntentName
    avatar_state: AvatarFinalState
    area_id: str | None = None
    area_name: str | None = None
    project_id: str | None = None
    project_name: str | None = None
    memory_saved: bool = False
    memory_blocked: bool = False
    action_event: ActionEvent | None = None


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    area_id: str | None = None
    project_id: str | None = None


class IntentRequest(BaseModel):
    text: str
    area_id: str | None = None
    project_id: str | None = None


class IntentMockResponse(BaseModel):
    provider: str = "airi-intent-mock"
    intent: IntentName
    confidence: float
    mock: bool = True


class CodingRunRequest(BaseModel):
    project_id: str
    provider: Literal["codex", "claude"] = "codex"
    instruction: str
    dry_run: bool = True
