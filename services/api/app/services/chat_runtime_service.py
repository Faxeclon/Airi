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
        global_memories = self._memory.relevant_for_context(None, None, limit=6)
        context_memories = self._memory.relevant_for_context(payload.area_id, payload.project_id, limit=6)

        provider_used = provider_choice
        try:
            if provider_choice == "gemini":
                reply = await self._reply_with_gemini(
                    message=payload.message,
                    intent=intent,
                    area_name=area_name,
                    project_name=project_name,
                    global_memories=global_memories,
                    context_memories=context_memories,
                )
                provider_used = "gemini"
            elif provider_choice in {"codex", "claude"}:
                reply = f"{provider_choice.title()} todavia no esta conectado. Use modo mock por ahora."
                provider_used = "mock_future_provider"
            else:
                reply = self._mock_reply(area_name, project_name, intent)
                provider_used = "mock"
            avatar_state = "success"
        except Exception as error:
            error_text = str(error)

            if "RESOURCE_EXHAUSTED" in error_text or "429" in error_text:
                reply = (
                    "Llegué al límite temporal de Gemini en la cuota actual. "
                    "Puedo seguir en modo local/mock por ahora, o puedes esperar un poco y volver a intentar."
                )
                provider_used = "gemini_quota_exhausted"
                avatar_state = "warning"
            elif "UNAVAILABLE" in error_text or "503" in error_text:
                reply = (
                    "Gemini está con alta demanda en este momento. "
                    "No es un error de Airi; prueba otra vez en unos minutos."
                )
                provider_used = "gemini_unavailable"
                avatar_state = "warning"
            else:
                reply = f"Gemini no respondió, usé modo mock. {self._mock_reply(area_name, project_name, intent)}"
                provider_used = "mock_fallback"
                avatar_state = "error"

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

        context_prompt = (
            f"Area actual: {area_name}\n"
            f"Proyecto actual: {project_name}\n"
            "Descripcion del proyecto: No disponible todavia.\n"
            f"Intencion detectada: {intent}\n\n"
            f"Memorias globales del usuario:\n{global_memory_lines}\n\n"
            f"Memorias del contexto actual:\n{context_memory_lines}\n\n"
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
            "Estoy en modo local por ahora, así que puedo responder de forma básica. "
            f"Contexto actual: {area_name} / {project_name}. "
            f"Intención detectada: {intent}."
        )