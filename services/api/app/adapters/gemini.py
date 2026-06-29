import os
from typing import Any

from services.api.app.adapters.base import AIProviderAdapter, ProviderResponse
from services.api.app.models import ChatRequest

try:
    from google import genai
    from google.genai import types
except ImportError:  # pragma: no cover - environment fallback
    genai = None
    types = None


DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class GeminiRuntimeProvider(AIProviderAdapter):
    name = "gemini-runtime"
    capabilities = {"chat", "classify_intent", "summarize"}

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self._api_key = api_key or os.getenv("GEMINI_API_KEY")
        self._model = model or os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
        self._client: Any | None = None
        if self._api_key and genai is not None:
            self._client = genai.Client(api_key=self._api_key)

    @property
    def model(self) -> str:
        return self._model

    def is_available(self) -> bool:
        return self._client is not None and types is not None

    async def chat(self, request: ChatRequest) -> ProviderResponse:
        if self._client is None or types is None:
            raise RuntimeError("Gemini runtime is not configured or google-genai is unavailable.")

        system_parts = [message.content for message in request.messages if message.role == "system"]
        user_parts = [message.content for message in request.messages if message.role != "system"]
        system_instruction = "\n\n".join(system_parts).strip() or None
        contents = "\n\n".join(user_parts).strip()

        response = self._client.models.generate_content(
            model=self._model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                max_output_tokens=240,
                temperature=0.4,
            ),
        )
        text = (response.text or "").strip()
        if not text:
            raise RuntimeError("Gemini returned an empty response.")
        return {
            "provider": self.name,
            "content": text,
            "metadata": {"model": self._model},
        }

    async def classify_intent(self, text: str) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "chat",
            "metadata": {"skipped": True, "reason": "intent is classified locally"},
        }

    async def summarize(self, text: str) -> ProviderResponse:
        if self._client is None or types is None:
            raise RuntimeError("Gemini runtime is not configured or google-genai is unavailable.")
        response = self._client.models.generate_content(
            model=self._model,
            contents=f"Resume brevemente este texto:\n{text}",
            config=types.GenerateContentConfig(max_output_tokens=120, temperature=0.2),
        )
        return {
            "provider": self.name,
            "content": (response.text or "").strip(),
            "metadata": {"model": self._model},
        }