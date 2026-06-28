from services.api.app.adapters.base import CodingProviderAdapter, ProviderResponse
from services.api.app.adapters.gemini import GeminiRuntimeProvider
from services.api.app.models import CodingRunRequest


class CodexCodingProvider(GeminiRuntimeProvider, CodingProviderAdapter):
    name = "codex-coding-mock"
    capabilities = {
        "chat",
        "classify_intent",
        "summarize",
        "code_edit",
        "run_commands",
        "read_repo",
    }

    async def code_edit(self, request: CodingRunRequest) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "Mock code edit prepared in an isolated workspace. No real files changed.",
            "metadata": {"mock": True, "project_id": request.project_id, "dry_run": request.dry_run},
        }

    async def run_commands(self, request: CodingRunRequest) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "Mock command run blocked until explicit approval.",
            "metadata": {"mock": True, "commands": [], "requires_approval": True},
        }

    async def read_repo(self, project_id: str) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "Mock repo summary.",
            "metadata": {"mock": True, "project_id": project_id},
        }
