import json
import re
import time
from dataclasses import dataclass, field

from services.api.app.adapters.ollama import OllamaRuntimeProvider
from services.api.app.actions.local_actions import (
    ALLOWED_ACTIONS,
    ACTION_LABELS,
    ActionDecision,
    ActionResult,
    confirmation_result,
    execute_action,
    is_blocked_request,
    match_deterministic,
    normalize_text,
)
from services.api.app.models import ChatMessage, ChatRequest

ACTION_CLASSIFIER_PROMPT = """Clasifica si el usuario pide una accion local permitida.
Devuelve solo JSON valido, sin markdown ni texto adicional.
Formato: {\"action_id\":\"none\",\"confidence\":0.0,\"needs_confirmation\":false,\"reason\":\"\"}
Acciones: open_vscode, open_spotify, open_youtube, open_youtube_music, open_chrome, open_airi_folder, none.
Si parece un comando permitido con errores de transcripcion, elige la accion mas probable y usa needs_confirmation=true.
Si no estas suficientemente seguro, usa confidence menor a 0.40. Si hay negacion, usa action_id=none.
Nunca inventes IDs, comandos, rutas ni URLs."""

POSITIVE_CONFIRMATIONS = {"si", "dale", "ok", "okay", "hazlo", "confirma", "correcto", "abrelo", "procede"}
NEGATIVE_CONFIRMATIONS = {"no", "cancela", "cancelar", "mejor no", "olvidalo", "no abras nada"}
PENDING_TTL_SECONDS = 90.0


@dataclass(frozen=True)
class PendingLocalAction:
    action_id: str
    label: str
    created_at: float
    original_message: str
    confidence: float


@dataclass
class ActionRouter:
    ollama: OllamaRuntimeProvider
    pending: dict[str, PendingLocalAction] = field(default_factory=dict)

    async def resolve(self, text: str, *, key: str = "default") -> ActionResult | None:
        now = time.monotonic()
        pending = self.pending.get(key)
        if pending is not None and now - pending.created_at > PENDING_TTL_SECONDS:
            self.pending.pop(key, None)
            if self._is_positive_confirmation(text):
                return ActionResult(pending.action_id, "Esa confirmacion ya expiro. Dime nuevamente que quieres abrir.", "local_action_pending", "warning")
            pending = None

        if pending is not None:
            if self._is_positive_confirmation(text):
                self.pending.pop(key, None)
                return execute_action(ActionDecision(pending.action_id, pending.confidence, False, "confirmation"))
            if self._is_negative_confirmation(text):
                self.pending.pop(key, None)
                return ActionResult(pending.action_id, "Entendido, no lo abrire.", "local_action_pending", "idle")
            self.pending.pop(key, None)

        if self._is_positive_confirmation(text) or self._is_negative_confirmation(text):
            return None

        decision = match_deterministic(text)
        if decision is None and not is_blocked_request(text) and self.ollama.is_configured():
            decision = await self._classify_with_ollama(text)
        if decision is None or decision.action_id == "none" or decision.confidence < 0.40:
            return None
        if decision.confidence < 0.80 or decision.needs_confirmation:
            self.pending[key] = PendingLocalAction(
                action_id=decision.action_id,
                label=ACTION_LABELS[decision.action_id],
                created_at=now,
                original_message=text,
                confidence=decision.confidence,
            )
            return confirmation_result(decision)
        return execute_action(decision)

    async def _classify_with_ollama(self, text: str) -> ActionDecision | None:
        try:
            response = await self.ollama.chat(ChatRequest(messages=[
                ChatMessage(role="system", content=ACTION_CLASSIFIER_PROMPT),
                ChatMessage(role="user", content=text),
            ]))
            return self._parse_decision(response["content"])
        except Exception:
            return None

    @staticmethod
    def _is_positive_confirmation(text: str) -> bool:
        return normalize_text(text) in POSITIVE_CONFIRMATIONS

    @staticmethod
    def _is_negative_confirmation(text: str) -> bool:
        return normalize_text(text) in NEGATIVE_CONFIRMATIONS

    @staticmethod
    def _parse_decision(raw: str) -> ActionDecision | None:
        cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.IGNORECASE | re.DOTALL).strip()
        cleaned = cleaned.replace("```json", "").replace("```", "").strip()
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if not match:
                return None
            try:
                payload = json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
        if not isinstance(payload, dict):
            return None
        action_id = payload.get("action_id")
        if action_id != "none" and action_id not in ALLOWED_ACTIONS:
            return None
        try:
            confidence = float(payload.get("confidence", 0.0))
        except (TypeError, ValueError):
            return None
        if not 0.0 <= confidence <= 1.0:
            return None
        return ActionDecision(
            action_id=action_id if isinstance(action_id, str) else "none",
            confidence=confidence,
            needs_confirmation=payload.get("needs_confirmation") is True,
            source="ollama",
        )
