from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class Area(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    color: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AreaCreate(BaseModel):
    name: str
    color: str | None = None


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    area_id: str
    name: str
    status: Literal["active", "paused", "archived"] = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProjectCreate(BaseModel):
    area_id: str
    name: str
    status: Literal["active", "paused", "archived"] = "active"


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    area_id: str | None = None
    project_id: str | None = None


class IntentRequest(BaseModel):
    text: str
    area_id: str | None = None
    project_id: str | None = None


class CodingRunRequest(BaseModel):
    project_id: str
    provider: Literal["codex", "claude"] = "codex"
    instruction: str
    dry_run: bool = True
