from services.api.app.adapters.base import AIProviderAdapter, ProviderResponse
from services.api.app.models import ChatRequest


class GeminiRuntimeProvider(AIProviderAdapter):
    name = "gemini-runtime-mock"
    capabilities = {"chat", "classify_intent", "summarize"}

    async def chat(self, request: ChatRequest) -> ProviderResponse:
        last_message = request.messages[-1].content if request.messages else ""
        return {
            "provider": self.name,
            "content": f"Mock Gemini response for: {last_message}",
            "metadata": {"mock": True, "used_memory_ids": []},
        }

    async def classify_intent(self, text: str) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "general_chat",
            "metadata": {"mock": True, "input": text},
        }

    async def summarize(self, text: str) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": text[:160],
            "metadata": {"mock": True},
        }
