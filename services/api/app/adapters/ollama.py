import os
from dataclasses import dataclass
from typing import Any

import httpx

from services.api.app.adapters.base import AIProviderAdapter, ProviderResponse
from services.api.app.models import ChatRequest, CodingRunRequest

DEFAULT_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5-coder:7b"
DEFAULT_OLLAMA_REASONING_MODEL = "qwen3:8b"
OLLAMA_TIMEOUT_SECONDS = 90.0


class OllamaRuntimeError(RuntimeError):
    pass


@dataclass(frozen=True)
class OllamaConfig:
    base_url: str
    model: str
    reasoning_model: str

    @classmethod
    def from_env(cls) -> "OllamaConfig":
        return cls(
            base_url=os.getenv("AIRI_OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL).rstrip("/"),
            model=os.getenv("AIRI_OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL),
            reasoning_model=os.getenv("AIRI_OLLAMA_REASONING_MODEL", DEFAULT_OLLAMA_REASONING_MODEL),
        )


class OllamaRuntimeProvider(AIProviderAdapter):
    name = "ollama-runtime"
    capabilities = {"chat", "classify_intent", "summarize"}

    def __init__(self, config: OllamaConfig | None = None) -> None:
        self.config = config or OllamaConfig.from_env()

    @property
    def model(self) -> str:
        return self.config.model

    @property
    def reasoning_model(self) -> str:
        return self.config.reasoning_model

    def is_configured(self) -> bool:
        return bool(self.config.base_url and self.config.model)

    async def chat(self, request: ChatRequest, *, reasoning: bool = False, timeout_seconds: float | None = None) -> ProviderResponse:
        if not self.is_configured():
            raise OllamaRuntimeError("Ollama no está configurado.")

        model = self.config.reasoning_model if reasoning else self.config.model
        messages = [
            {"role": message.role, "content": message.content}
            for message in request.messages
            if message.role in {"system", "user", "assistant"}
        ]
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.55,
                "num_predict": 900,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds or OLLAMA_TIMEOUT_SECONDS) as client:
                response = await client.post(f"{self.config.base_url}/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as error:
            raise OllamaRuntimeError("Ollama agotó el tiempo de espera (90 segundos).") from error
        except httpx.ConnectError as error:
            raise OllamaRuntimeError("No se pudo conectar con Ollama. Verifica que esté ejecutándose.") from error
        except httpx.HTTPStatusError as error:
            status_code = error.response.status_code
            if status_code == 404:
                message = "Ollama no encontró el modelo solicitado. Verifica que esté descargado."
            else:
                message = f"Ollama respondió con estado HTTP {status_code}."
            raise OllamaRuntimeError(message) from error
        except httpx.RequestError as error:
            raise OllamaRuntimeError("Ollama no respondió correctamente.") from error
        except ValueError as error:
            raise OllamaRuntimeError("Ollama devolvió una respuesta inválida.") from error

        try:
            content = str(data["message"]["content"]).strip()
        except (KeyError, TypeError) as error:
            raise OllamaRuntimeError("Ollama devolvió una respuesta sin contenido.") from error

        if not content:
            raise OllamaRuntimeError("Ollama devolvió una respuesta vacía.")

        return {
            "provider": self.name,
            "content": content,
            "metadata": {"model": model},
        }

    async def classify_intent(self, text: str) -> ProviderResponse:
        return {
            "provider": self.name,
            "content": "chat",
            "metadata": {"skipped": True, "reason": "intent is classified locally"},
        }

    async def summarize(self, text: str) -> ProviderResponse:
        response = await self.chat(
            ChatRequest(messages=[{"role": "user", "content": f"Resume brevemente este texto:\n{text}"}])
        )
        return response

    async def code_edit(self, request: CodingRunRequest) -> ProviderResponse:
        raise OllamaRuntimeError("Ollama no está habilitado como proveedor de coding todavía.")

    async def run_commands(self, request: CodingRunRequest) -> ProviderResponse:
        raise OllamaRuntimeError("Ollama no ejecuta comandos locales.")

    async def read_repo(self, project_id: str) -> ProviderResponse:
        raise OllamaRuntimeError("Ollama no lee repositorios locales todavía.")
