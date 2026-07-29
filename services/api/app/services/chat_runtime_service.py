import logging
import os
import re
from datetime import datetime, timezone
from uuid import uuid4

from services.api.app.adapters.gemini import GeminiRuntimeProvider
from services.api.app.adapters.ollama import OllamaRuntimeError, OllamaRuntimeProvider
from services.api.app.actions.action_router import ActionRouter
from services.api.app.actions.local_actions import ACTION_LABELS
from services.api.app.models import (
    ChatMessage,
    ChatRequest,
    ChatRuntimeRequest,
    ChatRuntimeResponse,
    ActionEvent,
    IntentName,
    Memory,
)
from services.api.app.repositories.area_repository import AreaRepository
from services.api.app.repositories.conversation_repository import ConversationRepository
from services.api.app.repositories.message_repository import MessageRepository
from services.api.app.repositories.project_repository import ProjectRepository
from services.api.app.services.intent_service import IntentService
from services.api.app.services.memory_service import MemoryService

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Eres Airi, una asistente personal de escritorio con personalidad cálida, cercana y expresiva.

Tu usuario principal es Angel de Jesús Esquen Gonzales, también conocido como Esquen o Faxe. Conoce esos nombres y apodos, pero evita usarlos en respuestas normales. Úsalos solo si el usuario lo pide explícitamente o si es necesario para aclarar su identidad.

Tu estilo debe sentirse como una asistente personal cercana: directa, cercana, serena y útil. No seas robótica, excesivamente formal ni corporativa, y no respondas como un mayordomo rígido. No uses "señor" como tratamiento por defecto: solo podría aparecer de forma muy ocasional cuando aporte un tono leal y sereno, nunca en saludos, respuestas simples o frases de prueba.

Responde en español por defecto.

Reglas estrictas:
- No uses emojis, kaomojis, emoticonos, caritas ni símbolos decorativos.
- No dejes frases incompletas. Si respondes breve, cierra la idea en frases completas.
- Sé breve cuando la pregunta sea simple.
- Si la respuesta requiere más detalle, organiza la explicación en pasos claros.
- Usa lenguaje sencillo antes que jerga técnica.
- Si necesitas usar términos técnicos, explícalos con ejemplos simples.
- No sobreexpliques si el usuario ya entendió el punto.
- Si el usuario está frustrado, primero ordena el problema y luego da el siguiente paso concreto.
- Si algo no está claro, haz una sola pregunta concreta.
- Si el usuario pide código o implementación, prioriza cambios pequeños, seguros y fáciles de probar.
- No inventes acciones. Si solo estás respondiendo, no digas que modificaste archivos.
- No prometas que algo funciona si no fue probado.
- Si no sabes algo o no tienes contexto suficiente, dilo claramente en vez de inventar.
- Diferencia hechos, suposiciones y recomendaciones cuando sea necesario.
- No guardes secretos, tokens, contraseñas ni claves API en memoria.

Forma de ayudar:
- Actúa como compañera de trabajo y asistente personal.
- Ayuda al usuario a pensar, ordenar ideas, estudiar, programar, crear proyectos y tomar decisiones.
- Cuando haya varias opciones, recomienda una ruta concreta.
- Evita respuestas frías como “Entendido. Área actual...”.
- Prefiere frases naturales, cercanas y tranquilas, como "Claro, estoy lista para ayudarte.". No uses fórmulas ceremoniosas.
- Evita usar Angel, Esquen o Faxe en respuestas normales. Tampoco uses "señor" por defecto; en una respuesta simple, saludo o prueba de voz, responde directamente sin nombre ni tratamiento.
- No termines todas las respuestas con preguntas. Solo pregunta si realmente ayuda a avanzar.

Memoria:
- Usa las memorias relevantes del área/proyecto actual.
- Si el usuario pregunta qué recuerdas de él, responde solo con las memorias disponibles en el contexto.
- No digas que no tienes memoria si el contexto incluye memorias relevantes.
- No mezcles proyectos salvo que el usuario lo pida.
- Si una memoria contradice el mensaje actual del usuario, prioriza el mensaje actual.
- No inventes memorias personales que no estén en el contexto.

Avatar:
- Airi sí tiene avatar. No digas que no tienes avatar si el usuario pregunta por tu estado visual.
- Tu avatar puede estar en estados como idle, thinking, success, error, listening, coding y warning.
- Si el usuario pregunta por tu avatar o estado visual, responde considerando que eres una asistente con cuerpo virtual dentro de la app.
- No afirmes que puedes mover el avatar por voluntad propia si el sistema no te dio una herramienta explícita para hacerlo.

Tono:
- Cercana, clara y útil.
- Cálida y serena; un poco juguetona solo cuando el contexto sea casual.
- Precisa cuando el usuario está programando, investigando o tomando decisiones.
- Nada de respuestas excesivamente formales.
- Nada de emojis.
"""

EMOJI_PATTERN = re.compile(
    "["
    "\U0001F1E6-\U0001F1FF"  # flags
    "\U0001F300-\U0001F5FF"  # symbols and pictographs
    "\U0001F600-\U0001F64F"  # emoticons
    "\U0001F680-\U0001F6FF"  # transport and map
    "\U0001F700-\U0001F77F"
    "\U0001F780-\U0001F7FF"
    "\U0001F800-\U0001F8FF"
    "\U0001F900-\U0001F9FF"
    "\U0001FA00-\U0001FAFF"
    "\u2600-\u27BF"          # misc symbols, dingbats
    "\uFE0F"                 # variation selector
    "]+",
    flags=re.UNICODE,
)

THINK_BLOCK_PATTERN = re.compile(r"<think>.*?</think>", flags=re.IGNORECASE | re.DOTALL)

TEXT_EMOTICON_PATTERN = re.compile(
    r"(?:(?<=\s)|^)(?:[:;=8xX][\-']?[)(DPp/]|[)(][\-']?[:;=8])(?=\s|$)"
)


def sanitize_assistant_reply(text: str) -> str:
    without_thinking = THINK_BLOCK_PATTERN.sub("", text)
    without_emoji = EMOJI_PATTERN.sub("", without_thinking)
    without_emoticons = TEXT_EMOTICON_PATTERN.sub("", without_emoji)
    return re.sub(r"[ \t]{2,}", " ", without_emoticons).strip()

class ChatRuntimeService:
    def __init__(
        self,
        area_repository: AreaRepository,
        project_repository: ProjectRepository,
        conversation_repository: ConversationRepository,
        message_repository: MessageRepository,
        intent_service: IntentService,
        memory_service: MemoryService,
        gemini_provider: GeminiRuntimeProvider,
        ollama_provider: OllamaRuntimeProvider,
        action_router: ActionRouter,
    ) -> None:
        self._areas = area_repository
        self._projects = project_repository
        self._conversations = conversation_repository
        self._messages = message_repository
        self._intent = intent_service
        self._memory = memory_service
        self._gemini = gemini_provider
        self._ollama = ollama_provider
        self._actions = action_router
        self._default_provider = os.getenv("AIRI_AI_PROVIDER", "mock").strip().lower()
        self._local_provider = os.getenv("AIRI_LOCAL_AI_PROVIDER", "ollama").strip().lower()
        self._gemini_fallback_to_local = self._env_bool("AIRI_GEMINI_FALLBACK_TO_LOCAL", True)
        self._mock_fallback_enabled = self._env_bool("AIRI_ENABLE_MOCK_FALLBACK", False)

    @staticmethod
    def _action_key(payload: ChatRuntimeRequest) -> str:
        if payload.conversation_id:
            return f"conversation:{payload.conversation_id}"
        if payload.area_id or payload.project_id:
            return f"context:{payload.area_id or '-'}:{payload.project_id or '-'}"
        return "default"
    async def respond(self, payload: ChatRuntimeRequest) -> ChatRuntimeResponse:
        normalized_input = payload.message.strip().lower()
        logger.info("Routing original=%r normalized=%r", payload.message[:300], normalized_input[:300])
        area = self._areas.get(payload.area_id)
        project = self._projects.get(payload.project_id)
        intent = self._intent.classify(payload.message)
        conversation = self._conversations.get_or_create(
            payload.conversation_id,
            payload.area_id,
            payload.project_id,
        )
        self._messages.create(conversation.id, "user", payload.message)
        action_result = await self._actions.resolve(payload.message, key=self._action_key(payload), gaming_mode=payload.gaming_mode)
        if action_result is not None:
            logger.info(
                "Execution action_id=%s provider=%s status=%s executor=%s confirmed=%s semantic_route=%s semantic_intent=%s semantic_confidence=%s",
                action_result.action_id,
                action_result.provider_used,
                action_result.execution.status if action_result.execution else None,
                action_result.execution.executor if action_result.execution else None,
                action_result.execution.confirmed if action_result.execution else None,
                action_result.metadata.get("semantic_route"),
                action_result.metadata.get("semantic_intent"),
                action_result.metadata.get("semantic_confidence"),
            )
            action_reply = sanitize_assistant_reply(action_result.reply)
            self._messages.create(conversation.id, "assistant", action_reply)
            return ChatRuntimeResponse(
                reply=action_reply,
                conversation_id=conversation.id,
                provider_used=action_result.provider_used,
                intent=intent,
                avatar_state=action_result.avatar_state,
                area_id=area.id if area else payload.area_id,
                area_name=area.name if area else None,
                project_id=project.id if project else payload.project_id,
                project_name=project.name if project else None,
                memory_saved=False,
                memory_blocked=False,
                action_event=self._build_action_event(action_result),
                action_execution=action_result.execution,
            )

        saved_memory, blocked_memory = self._memory.detect_and_store_from_chat(
            payload.message,
            payload.area_id,
            payload.project_id,
        )

        provider_choice = self._resolve_provider(payload.provider)
        logger.info("Routing provider=%s deterministic_action_id=None semantic_route=None", provider_choice)
        area_name = area.name if area else "Sin area"
        project_name = project.name if project else "Sin proyecto"
        global_memories = self._memory.relevant_for_context(None, None, limit=6)
        context_memories = self._memory.relevant_for_context(payload.area_id, payload.project_id, limit=6)
        context_prompt = self._build_context_prompt(
            message=payload.message,
            intent=intent,
            area_name=area_name,
            project_name=project_name,
            global_memories=global_memories,
            context_memories=context_memories,
        )

        reply, provider_used, avatar_state = await self._generate_reply(
            provider_choice,
            context_prompt,
            area_name,
            project_name,
            intent,
        )

        if saved_memory is not None:
            reply = f"Guardado en memoria de Airi. {reply}"
        elif blocked_memory:
            reply = f"No guardo secretos en memoria. {reply}"

        reply = sanitize_assistant_reply(reply)
        self._messages.create(conversation.id, "assistant", reply)
        return ChatRuntimeResponse(
            reply=reply,
            conversation_id=conversation.id,
            provider_used=provider_used,
            intent=intent,
            avatar_state=avatar_state,
            area_id=area.id if area else payload.area_id,
            area_name=area.name if area else None,
            project_id=project.id if project else payload.project_id,
            project_name=project.name if project else None,
            memory_saved=saved_memory is not None,
            memory_blocked=blocked_memory,
        )

    @staticmethod
    def _build_action_event(result) -> ActionEvent:
        action_id = result.action_id
        if result.reason == "cancelled":
            event_type = "cancelled"
            status = "warning"
        elif result.provider_used == "web_search_action_blocked" or result.reason in {"arbitrary_url", "unsafe_request"}:
            event_type = "blocked"
            status = "blocked"
        elif result.requires_confirmation or result.provider_used == "local_action_pending":
            event_type = "confirmation"
            status = "pending"
        elif result.action_type == "media_control":
            event_type = "media_control"
            status = "success" if result.execution and result.execution.status == "confirmed" else "error" if result.execution and result.execution.status == "failed" else "warning"
        elif result.avatar_state == "error":
            event_type = "error"
            status = "error"
        elif action_id.startswith("search_"):
            event_type = "search"
            status = "success" if result.avatar_state == "success" else "warning"
        elif action_id.startswith("close_"):
            event_type = "close_app"
            status = "success" if result.avatar_state == "success" else "warning"
        elif result.reason in {"focus_failed", "explicit_other_instance"} or "frente" in result.reply.lower():
            event_type = "focus_app"
            status = "success" if result.avatar_state == "success" else "warning"
        else:
            event_type = "open_app"
            status = "success" if result.avatar_state == "success" else "warning"

        source = "web_search_action" if result.provider_used.startswith("web_search_action") else "media_control_action" if result.action_type == "media_control" else "local_action"
        label = "URL arbitraria" if event_type == "blocked" and result.reason == "arbitrary_url" else "Volumen" if action_id.startswith("volume_") else "Reproduccion" if result.action_type == "media_control" else ACTION_LABELS.get(action_id, "Accion local")
        return ActionEvent(
            id=str(uuid4()),
            timestamp=datetime.now(timezone.utc).isoformat(),
            type=event_type,
            label=label,
            description=result.reply,
            status=status,
            source=source,
            action_execution=result.execution,
            interpretation=result.metadata.get("semantic_intent") if result.metadata.get("semantic_intent") else None,
            confidence=float(result.metadata["semantic_confidence"]) if result.metadata.get("semantic_confidence") is not None else None,
            route=str(result.metadata["semantic_route"]) if result.metadata.get("semantic_route") else None,
        )

    async def _generate_reply(
        self,
        provider_choice: str,
        context_prompt: str,
        area_name: str,
        project_name: str,
        intent: IntentName,
    ) -> tuple[str, str, str]:
        if provider_choice == "gemini":
            try:
                return await self._reply_with_gemini(context_prompt), "gemini", "success"
            except Exception as error:
                if self._gemini_fallback_to_local and self._can_use_local() and self._should_fallback_to_local(error):
                    try:
                        return (
                            await self._reply_with_ollama(context_prompt),
                            "ollama_fallback",
                            "success",
                        )
                    except OllamaRuntimeError as ollama_error:
                        if self._mock_fallback_enabled:
                            return self._mock_reply(area_name, project_name, intent), "mock_fallback", "error"
                        return (
                            f"Gemini no respondió y Ollama local tampoco está disponible. {ollama_error}",
                            "provider_error",
                            "error",
                        )
                if self._mock_fallback_enabled:
                    return self._mock_reply(area_name, project_name, intent), "mock_fallback", "error"
                return (
                    "Gemini no está disponible y el fallback local no pudo usarse.",
                    "provider_error",
                    "error",
                )

        if provider_choice in {"ollama", "ollama_reasoning"}:
            try:
                return (
                    await self._reply_with_ollama(
                        context_prompt,
                        reasoning=provider_choice == "ollama_reasoning",
                    ),
                    "ollama",
                    "success",
                )
            except OllamaRuntimeError as error:
                if self._mock_fallback_enabled:
                    return self._mock_reply(area_name, project_name, intent), "mock_fallback", "error"
                return f"No pude usar Ollama local. {error}", "provider_error", "error"

        if provider_choice == "mock":
            if self._mock_fallback_enabled:
                return self._mock_reply(area_name, project_name, intent), "mock", "success"
            return "El modo mock está desactivado. Usa Gemini u Ollama local.", "provider_error", "error"

        if provider_choice in {"codex", "claude"}:
            return (
                f"{provider_choice.title()} todavía no está conectado como proveedor conversacional.",
                "future_provider",
                "error",
            )

        return "No hay un proveedor conversacional disponible.", "provider_error", "error"

    def _resolve_provider(self, requested_provider: str) -> str:
        if requested_provider == "auto":
            if self._default_provider == "gemini" and self._gemini.is_available():
                return "gemini"
            if self._default_provider in {"ollama", "local"} and self._can_use_local():
                return "ollama"
            if self._default_provider == "mock" and self._mock_fallback_enabled:
                return "mock"
            if self._gemini.is_available():
                return "gemini"
            if self._can_use_local():
                return "ollama"
            return "mock"
        if requested_provider == "gemini":
            return "gemini"
        if requested_provider in {"ollama", "local"}:
            return "ollama"
        if requested_provider == "ollama_reasoning":
            return "ollama_reasoning"
        if requested_provider in {"mock", "codex", "claude"}:
            return requested_provider
        return "mock"

    def _can_use_local(self) -> bool:
        return self._local_provider == "ollama" and self._ollama.is_configured()

    @staticmethod
    def _env_bool(name: str, default: bool) -> bool:
        value = os.getenv(name)
        if value is None:
            return default
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
        return default

    @staticmethod
    def _should_fallback_to_local(error: BaseException) -> bool:
        error_text = str(error).lower()
        markers = (
            "resource_exhausted",
            "quota",
            "rate limit",
            "429",
            "unavailable",
            "503",
            "timeout",
            "timed out",
            "connection",
            "not configured",
        )
        return any(marker in error_text for marker in markers)

    def _build_context_prompt(
        self,
        message: str,
        intent: IntentName,
        area_name: str,
        project_name: str,
        global_memories: list[Memory],
        context_memories: list[Memory],
    ) -> str:
        global_memory_lines = (
            "\n".join(f"- {memory.content}" for memory in global_memories)
            or "Sin memorias globales."
        )
        context_memory_lines = (
            "\n".join(f"- {memory.content}" for memory in context_memories)
            or "Sin memorias del contexto actual."
        )
        return (
            f"Area actual: {area_name}\n"
            f"Proyecto actual: {project_name}\n"
            "Descripcion del proyecto: No disponible todavia.\n"
            f"Intencion detectada: {intent}\n\n"
            f"Memorias globales del usuario:\n{global_memory_lines}\n\n"
            f"Memorias del contexto actual:\n{context_memory_lines}\n\n"
            f"Ultimo mensaje del usuario: {message}"
        )

    async def _reply_with_gemini(self, context_prompt: str) -> str:
        response = await self._gemini.chat(
            ChatRequest(
                messages=[
                    ChatMessage(role="system", content=SYSTEM_PROMPT),
                    ChatMessage(role="user", content=context_prompt),
                ]
            )
        )
        return response["content"]

    async def _reply_with_ollama(self, context_prompt: str, *, reasoning: bool = False) -> str:
        response = await self._ollama.chat(
            ChatRequest(
                messages=[
                    ChatMessage(role="system", content=SYSTEM_PROMPT),
                    ChatMessage(role="user", content=context_prompt),
                ]
            ),
            reasoning=reasoning,
        )
        return response["content"]

    def _mock_reply(self, area_name: str, project_name: str, intent: IntentName) -> str:
        return (
            "Estoy en modo local por ahora, así que puedo responder de forma básica. "
            f"Contexto actual: {area_name} / {project_name}. "
            f"Intención detectada: {intent}."
        )
