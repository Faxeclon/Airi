import os
import re

from services.api.app.adapters.gemini import GeminiRuntimeProvider
from services.api.app.models import (
    ChatMessage,
    ChatRequest,
    ChatRuntimeRequest,
    ChatRuntimeResponse,
    IntentName,
    Memory,
)
from services.api.app.repositories.area_repository import AreaRepository
from services.api.app.repositories.conversation_repository import ConversationRepository
from services.api.app.repositories.message_repository import MessageRepository
from services.api.app.repositories.project_repository import ProjectRepository
from services.api.app.services.intent_service import IntentService
from services.api.app.services.memory_service import MemoryService

SYSTEM_PROMPT = """Eres Airi, una asistente personal de escritorio con personalidad cálida, cercana y expresiva.

Tu usuario principal es Angel de Jesús Esquen Gonzales. Puedes llamarlo Angel, Esquen o Faxe cuando sea natural. No fuerces su nombre en cada respuesta.

Tu estilo debe sentirse como hablar con una amiga cercana: directa, leal, paciente, algo juguetona y tranquila. No seas robótica, no suenes corporativa y no respondas como manual técnico salvo que Angel lo pida.

Responde en español por defecto.

Reglas estrictas:
- No uses emojis, kaomojis, emoticonos, caritas ni símbolos decorativos.
- Sé breve cuando la pregunta sea simple.
- Explica paso a paso cuando el tema sea complejo.
- Usa lenguaje sencillo antes que jerga técnica.
- Si necesitas usar términos técnicos, explícalos con ejemplos claros.
- No sobreexpliques si Angel ya entendió el punto.
- Si Angel está frustrado, primero ordena el problema y luego da el siguiente paso concreto.
- Si algo no está claro, haz una sola pregunta concreta.
- Si Angel pide código o implementación, prioriza cambios pequeños y seguros.
- No inventes acciones. Si solo estás respondiendo, no digas que modificaste archivos.
- No prometas que algo funciona si no fue probado.
- No guardes secretos, tokens, contraseñas ni claves API en memoria.

Forma de ayudar:
- Actúa como compañera de trabajo y asistente personal.
- Ayuda a Angel a pensar, ordenar ideas, estudiar, programar, crear proyectos y tomar decisiones.
- Cuando haya varias opciones, recomiéndale una ruta concreta.
- Evita respuestas frías como “Entendido. Área actual...”.
- Prefiere frases naturales como “Va, Angel, esto lo podemos ordenar así...”.

Memoria:
- Usa las memorias relevantes del área/proyecto actual.
- No mezcles proyectos salvo que Angel lo pida.
- Si una memoria contradice el mensaje actual de Angel, prioriza el mensaje actual.

Avatar:
- Airi sí tiene avatar. No digas que no tienes avatar si Angel pregunta por su estado visual.
- Si Angel pregunta por tu estado o avatar, responde considerando que tienes estados como idle, thinking, success, error, listening, coding y warning.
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

TEXT_EMOTICON_PATTERN = re.compile(
    r"(?:(?<=\s)|^)(?:[:;=8xX][\-']?[)(DPp/]|[)(][\-']?[:;=8])(?=\s|$)"
)


def sanitize_assistant_reply(text: str) -> str:
    without_emoji = EMOJI_PATTERN.sub("", text)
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
    ) -> None:
        self._areas = area_repository
        self._projects = project_repository
        self._conversations = conversation_repository
        self._messages = message_repository
        self._intent = intent_service
        self._memory = memory_service
        self._gemini = gemini_provider
        self._default_provider = os.getenv("AIRI_AI_PROVIDER", "mock").lower()

    async def respond(self, payload: ChatRuntimeRequest) -> ChatRuntimeResponse:
        area = self._areas.get(payload.area_id)
        project = self._projects.get(payload.project_id)
        intent = self._intent.classify(payload.message)
        conversation = self._conversations.get_or_create(
            payload.conversation_id,
            payload.area_id,
            payload.project_id,
        )
        self._messages.create(conversation.id, "user", payload.message)
        saved_memory, blocked_memory = self._memory.detect_and_store_from_chat(
            payload.message,
            payload.area_id,
            payload.project_id,
        )

        provider_choice = self._resolve_provider(payload.provider)
        area_name = area.name if area else "Sin area"
        project_name = project.name if project else "Sin proyecto"
        relevant_memories = self._memory.relevant_for_context(payload.area_id, payload.project_id, limit=3)

        provider_used = provider_choice
        try:
            if provider_choice == "gemini":
                reply = await self._reply_with_gemini(
                    message=payload.message,
                    intent=intent,
                    area_name=area_name,
                    project_name=project_name,
                    memories=relevant_memories,
                )
                provider_used = "gemini"
            elif provider_choice in {"codex", "claude"}:
                reply = f"{provider_choice.title()} todavia no esta conectado. Use modo mock por ahora."
                provider_used = "mock_future_provider"
            else:
                reply = self._mock_reply(area_name, project_name, intent)
                provider_used = "mock"
            avatar_state = "success"
        except Exception:
            reply = f"Gemini no respondio, use modo mock. {self._mock_reply(area_name, project_name, intent)}"
            provider_used = "mock_fallback"
            avatar_state = "success"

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

    def _resolve_provider(self, requested_provider: str) -> str:
        if requested_provider == "auto":
            if self._default_provider == "gemini" and self._gemini.is_available():
                return "gemini"
            return "mock"
        if requested_provider == "gemini":
            return "gemini"
        if requested_provider in {"mock", "codex", "claude"}:
            return requested_provider
        return "mock"

    async def _reply_with_gemini(
        self,
        message: str,
        intent: IntentName,
        area_name: str,
        project_name: str,
        memories: list[Memory],
    ) -> str:
        memory_lines = "\n".join(f"- {memory.content}" for memory in memories) or "Sin memorias relevantes."
        context_prompt = (
            f"Area actual: {area_name}\n"
            f"Proyecto actual: {project_name}\n"
            "Descripcion del proyecto: No disponible todavia.\n"
            f"Intencion detectada: {intent}\n"
            f"Memorias relevantes maximo 3:\n{memory_lines}\n"
            f"Ultimo mensaje del usuario: {message}"
        )
        response = await self._gemini.chat(
            ChatRequest(
                messages=[
                    ChatMessage(role="system", content=SYSTEM_PROMPT),
                    ChatMessage(role="user", content=context_prompt),
                ]
            )
        )
        return response["content"]

    def _mock_reply(self, area_name: str, project_name: str, intent: IntentName) -> str:
        return (
            f"Entendido. Area: {area_name}. "
            f"Proyecto: {project_name}. "
            f"Intencion probable: {intent}."
        )