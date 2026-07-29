"""Local, JSON-only semantic translator for unresolved action language."""

from __future__ import annotations

import json
import os
import re
from dataclasses import replace
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from services.api.app.actions.action_intent_registry import action_id_for_intent, get_action_spec
from services.api.app.adapters.ollama import OllamaRuntimeError, OllamaRuntimeProvider
from services.api.app.models import ChatMessage, ChatRequest


SemanticRoute = Literal["action", "chat", "clarify", "plan", "fresh_info"]
SemanticIntent = Literal[
    "media.pause", "media.play", "media.next", "media.previous", "media.stop",
    "system.volume_up", "system.volume_down", "system.volume_mute", "app.open", "app.close",
]
SemanticTarget = Literal[
    "active_media", "spotify", "youtube_music", "windows", "vscode", "youtube", "chrome",
    "airi_folder", "discord", "whatsapp", "steam",
]


class SemanticClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route: SemanticRoute
    intent: SemanticIntent | None = None
    target: SemanticTarget | None = None
    parameters: dict[str, str] = Field(default_factory=dict)
    confidence: float = Field(ge=0.0, le=1.0)
    requires_confirmation: bool = False
    reason: str = Field(default="", max_length=160)


class SemanticRouterError(RuntimeError):
    def __init__(self, code: str, user_message: str, technical_message: str | None = None) -> None:
        super().__init__(user_message)
        self.code = code
        self.user_message = user_message
        self.technical_message = technical_message


SEMANTIC_ROUTER_PROMPT = """Eres un clasificador de acciones locales, no un asistente conversacional.
Devuelve exclusivamente un JSON válido, sin markdown ni texto adicional.
Esquema exacto: {"route":"action|chat|clarify|plan|fresh_info","intent":"media.pause|null","target":"active_media|null","parameters":{},"confidence":0.0,"requires_confirmation":false,"reason":""}
Intents permitidos: media.pause, media.play, media.next, media.previous, media.stop, system.volume_up, system.volume_down, system.volume_mute, app.open, app.close.
Targets permitidos: active_media, spotify, youtube_music, windows, vscode, youtube, chrome, airi_folder, discord, whatsapp, steam.
Respeta negaciones, preguntas explicativas y solicitudes futuras o temporales: no las conviertas en action.
Los errores de transcripción pueden seguir siendo action si la intención es clara.
Usa clarify si falta un objetivo importante o la confianza es insuficiente.
Usa plan para varias acciones y fresh_info para información actual/externa.
Nunca afirmes haber ejecutado nada. No inventes intents, targets ni parámetros."""


class SemanticActionRouter:
    def __init__(self, ollama: OllamaRuntimeProvider | None = None) -> None:
        self._ollama = ollama or OllamaRuntimeProvider()
        semantic_model = os.getenv("AIRI_SEMANTIC_ROUTER_MODEL", "").strip()
        if semantic_model and hasattr(self._ollama, "config"):
            self._ollama = OllamaRuntimeProvider(replace(self._ollama.config, model=semantic_model))
        self._enabled = _env_bool("AIRI_SEMANTIC_ROUTER_ENABLED", True)
        self._timeout_seconds = _env_float("AIRI_SEMANTIC_ROUTER_TIMEOUT_SECONDS", 12.0)

    @property
    def enabled(self) -> bool:
        return self._enabled and self._ollama.is_configured()

    async def classify(self, text: str) -> SemanticClassification:
        if not self.enabled:
            raise SemanticRouterError("semantic_router_unavailable", "No entendí con suficiente seguridad qué acción querías realizar.")
        try:
            response = await self._ollama.chat(
                ChatRequest(messages=[
                    ChatMessage(role="system", content=SEMANTIC_ROUTER_PROMPT),
                    ChatMessage(role="user", content=text[:500]),
                ]),
                timeout_seconds=self._timeout_seconds,
            )
        except OllamaRuntimeError as error:
            code = "semantic_router_timeout" if "tiempo" in str(error).lower() or "timeout" in str(error).lower() else "semantic_router_unavailable"
            raise SemanticRouterError(code, "No entendí con suficiente seguridad qué acción querías realizar.", str(error)[:200]) from error
        raw = re.sub(r"<think>.*?</think>", "", response["content"], flags=re.IGNORECASE | re.DOTALL).strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        try:
            payload = json.loads(raw)
            classification = SemanticClassification.model_validate(payload)
        except (json.JSONDecodeError, ValidationError, TypeError) as error:
            raise SemanticRouterError("semantic_router_invalid_json", "No entendí con suficiente seguridad qué acción querías realizar.", f"{type(error).__name__}: {str(error)[:160]}") from error
        self.validate_classification(classification)
        return classification

    @staticmethod
    def validate_classification(classification: SemanticClassification) -> None:
        if classification.route != "action":
            return
        spec = get_action_spec(classification.intent)
        if spec is None:
            raise SemanticRouterError("semantic_router_unknown_intent", "No entendí con suficiente seguridad qué acción querías realizar.")
        if classification.target not in spec.targets:
            raise SemanticRouterError("semantic_router_invalid_target", "Necesito un destino más claro para esa acción.")
        if action_id_for_intent(classification.intent or "", classification.target) is None:
            raise SemanticRouterError("semantic_router_unknown_intent", "No entendí con suficiente seguridad qué acción querías realizar.")


def looks_like_local_action_request(text: str) -> bool:
    normalized = _normalize(text)
    if normalized.startswith(("por que ", "porque ", "como ", "explicame ", "dime ", "que ")):
        return False
    if normalized.startswith(("no ", "nunca ")) or " no " in f" {normalized} ":
        return False
    if any(marker in normalized for marker in ("cuando termine", "en cinco minutos", "dentro de", "despues de", "cuando acabe", "cuando termine la partida")):
        return False
    action_words = ("pausa", "pausar", "ponen pausa", "reanuda", "continua", "sigue", "deten", "para", "pares", "reproduce", "reproducir", "deje de sonar", "haz que", "abre", "abrir", "cierra", "sube", "baja", "silencia", "mutea", "siguiente", "anterior", "pasa", "cambia")
    targets = ("musica", "cancion", "reproduccion", "spotify", "youtube music", "audio", "pista", "sonando", "escuchando", "de sonar", "anterior", "discord", "chrome", "steam", "whatsapp", "vscode", "volumen", "sonido")
    return any(word in normalized for word in action_words) and any(target in normalized for target in targets)


def is_compound_action_request(text: str) -> bool:
    """Detect multiple actionable clauses before any deterministic execution."""
    normalized = _normalize(text)
    if not re.search(r"\b(?:y|luego|despues|ademas)\b|,", normalized):
        return False
    action_patterns = (
        r"\b(?:abre|abrir|inicia|cierra|cerrar|pausa|reanuda|reproduce|reproducir|deten|detiene|para|pares|pasa|cambia|sube|baja|silencia|mutea)\b",
        r"\b(?:pon|ponga)\s+(?:en\s+)?pausa\b",
        r"\b(?:dale|vuelve\s+a)\s+(?:play|reproducir)\b",
    )
    return sum(len(re.findall(pattern, normalized)) for pattern in action_patterns) >= 2


def _normalize(text: str) -> str:
    import unicodedata
    return re.sub(r"\s+", " ", "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")).strip()


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}


def _env_float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
        return value if value > 0 else default
    except ValueError:
        return default
