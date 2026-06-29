import logging
import os
from typing import Any

from services.api.app.adapters.base import AIProviderAdapter, ProviderResponse
from services.api.app.models import ChatRequest

logger = logging.getLogger("airi.providers.gemini")

try:
    from google import genai
    from google.genai import types
    SDK_LOADED = True
except ImportError as import_error:  # pragma: no cover - environment fallback
    genai = None
    types = None
    SDK_LOADED = False
    SDK_IMPORT_ERROR = import_error
else:
    SDK_IMPORT_ERROR = None

CHAT_MAX_OUTPUT_TOKENS = 1024
CHAT_TEMPERATURE = 0.55

SUMMARY_MAX_OUTPUT_TOKENS = 180
SUMMARY_TEMPERATURE = 0.2
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


def sanitize_error_message(message: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    sanitized = message
    if api_key:
        sanitized = sanitized.replace(api_key, "[REDACTED]")
    return sanitized[:500]


class GeminiRuntimeProvider(AIProviderAdapter):
    name = "gemini-runtime"
    capabilities = {"chat", "classify_intent", "summarize"}

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self._api_key = api_key or os.getenv("GEMINI_API_KEY")
        self._model = model or os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
        self._client: Any | None = None
        self._last_error_type: str | None = None
        self._last_error_message: str | None = None

        logger.info(
            "Gemini provider init: sdk_loaded=%s api_key_present=%s model=%s",
            SDK_LOADED,
            bool(self._api_key),
            self._model,
        )

        if not SDK_LOADED:
            self._record_error(SDK_IMPORT_ERROR or RuntimeError("google-genai import failed"))
            return
        if not self._api_key:
            self._record_error(RuntimeError("GEMINI_API_KEY is not configured."))
            return

        try:
            self._client = genai.Client(api_key=self._api_key)
            self._clear_error()
        except Exception as error:  # pragma: no cover - depends on SDK internals
            self._record_error(error)

    @property
    def model(self) -> str:
        return self._model

    def is_available(self) -> bool:
        return self._client is not None and types is not None

    def status(self) -> dict[str, object]:
        return {
            "available": self.is_available(),
            "sdk_loaded": SDK_LOADED,
            "api_key_present": bool(self._api_key),
            "model": self._model,
            "last_error_type": self._last_error_type,
            "last_error_message": self._last_error_message,
        }

    async def chat(self, request: ChatRequest) -> ProviderResponse:
        if self._client is None or types is None:
            error = RuntimeError("Gemini runtime is not configured or google-genai is unavailable.")
            self._record_error(error)
            raise error

        system_parts = [message.content for message in request.messages if message.role == "system"]
        user_parts = [message.content for message in request.messages if message.role != "system"]
        system_instruction = "\n\n".join(system_parts).strip() or None
        contents = "\n\n".join(user_parts).strip()

        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    max_output_tokens=CHAT_MAX_OUTPUT_TOKENS,
                    temperature=CHAT_TEMPERATURE,
                ),
            )
            text = (getattr(response, "text", None) or "").strip()
            if not text:
                raise RuntimeError("Gemini returned an empty response.")
            self._clear_error()
            return {
                "provider": self.name,
                "content": text,
                "metadata": {"model": self._model},
            }
        except Exception as error:
            self._record_error(error)
            raise

    async def classify_intent(self, text: str) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "chat",
            "metadata": {"skipped": True, "reason": "intent is classified locally"},
        }

    async def summarize(self, text: str) -> ProviderResponse:
        if self._client is None or types is None:
            error = RuntimeError("Gemini runtime is not configured or google-genai is unavailable.")
            self._record_error(error)
            raise error
        try:
            response = self._client.models.generate_content(
                model=self._model,
                contents=f"Resume brevemente este texto:\n{text}",
                config=types.GenerateContentConfig(max_output_tokens=SUMMARY_MAX_OUTPUT_TOKENS, temperature=SUMMARY_TEMPERATURE),
            )
            self._clear_error()
            return {
                "provider": self.name,
                "content": (getattr(response, "text", None) or "").strip(),
                "metadata": {"model": self._model},
            }
        except Exception as error:
            self._record_error(error)
            raise

    def _record_error(self, error: BaseException) -> None:
        self._last_error_type = type(error).__name__
        self._last_error_message = sanitize_error_message(str(error))
        logger.warning(
            "Gemini provider error: type=%s message=%s",
            self._last_error_type,
            self._last_error_message,
        )

    def _clear_error(self) -> None:
        self._last_error_type = None
        self._last_error_message = None