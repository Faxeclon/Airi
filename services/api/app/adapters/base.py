from abc import ABC, abstractmethod
from typing import Literal, TypedDict

from services.api.app.models import ChatRequest, CodingRunRequest

AICapability = Literal[
    "chat",
    "classify_intent",
    "summarize",
    "code_edit",
    "run_commands",
    "read_repo",
]


class ProviderResponse(TypedDict):
    provider: str
    content: str
    metadata: dict[str, object]


class AIProviderAdapter(ABC):
    name: str
    capabilities: set[AICapability]

    @abstractmethod
    async def chat(self, request: ChatRequest) -> ProviderResponse:
        raise NotImplementedError

    @abstractmethod
    async def classify_intent(self, text: str) -> ProviderResponse:
        raise NotImplementedError

    @abstractmethod
    async def summarize(self, text: str) -> ProviderResponse:
        raise NotImplementedError


class CodingProviderAdapter(AIProviderAdapter):
    @abstractmethod
    async def code_edit(self, request: CodingRunRequest) -> ProviderResponse:
        raise NotImplementedError

    @abstractmethod
    async def run_commands(self, request: CodingRunRequest) -> ProviderResponse:
        raise NotImplementedError

    @abstractmethod
    async def read_repo(self, project_id: str) -> ProviderResponse:
        raise NotImplementedError
