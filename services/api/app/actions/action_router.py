import json
import re
import logging
import time
from dataclasses import dataclass, field

from services.api.app.adapters.ollama import OllamaRuntimeProvider
from services.api.app.actions.local_actions import (
    ALLOWED_ACTIONS, ACTION_LABELS, ActionDecision, ActionResult, confirmation_result,
    blocked_action_request, execute_action, extract_search_decision, is_ambiguous_volume_request, is_blocked_request, is_explanatory_request, is_media_negation, is_player_volume_percentage_request, is_player_volume_request, match_deterministic, normalize_action_command, normalize_text, requests_other_instance,
    search_without_query, unsupported_tab_request,
)
from services.api.app.actions.local_actions import has_action_target, has_explicit_action_intent
from services.api.app.models import ChatMessage, ChatRequest

logger = logging.getLogger(__name__)

ACTION_CLASSIFIER_PROMPT = """Clasifica si el usuario pide una accion local permitida.
Devuelve solo JSON valido, sin markdown ni texto adicional.
Formato: {\"action_id\":\"none\",\"confidence\":0.0,\"needs_confirmation\":true,\"reason\":\"\"}
Acciones: open_vscode, open_spotify, open_youtube, open_youtube_music, open_chrome, open_airi_folder, open_discord, open_whatsapp, open_steam, close_vscode, close_spotify, close_discord, close_whatsapp, close_steam, close_chrome, search_web, search_youtube, search_youtube_music, search_spotify, media_play, media_pause, media_play_pause, media_next, media_previous, media_stop, volume_up, volume_down, volume_mute, none.
Si parece un comando permitido con errores de transcripcion, elige la accion mas probable y usa needs_confirmation=true.
Cerrar una app siempre requiere needs_confirmation=true. Si no estas seguro usa confidence menor a 0.40. Si hay negacion usa action_id=none.
Nunca inventes IDs, comandos, rutas ni URLs."""

POSITIVE_CONFIRMATIONS = {"si", "dale", "ok", "okay", "hazlo", "confirma", "correcto", "abrelo", "procede", "abre otra", "otra ventana", "abre otra ventana", "abre otra instancia"}
NEGATIVE_CONFIRMATIONS = {"no", "cancela", "cancelar", "mejor no", "olvidalo", "no abras nada", "no cierres nada"}
PENDING_TTL_SECONDS = 90.0


@dataclass(frozen=True)
class PendingLocalAction:
    action_id: str
    action_type: str
    label: str
    created_at: float
    original_message: str
    confidence: float
    reason: str | None = None


@dataclass
class ActionRouter:
    ollama: OllamaRuntimeProvider
    pending: dict[str, PendingLocalAction] = field(default_factory=dict)

    async def resolve(self, text: str, *, key: str = "default", gaming_mode: bool = False) -> ActionResult | None:
        now = time.monotonic()
        pending = self.pending.get(key)
        if pending is not None and now - pending.created_at > PENDING_TTL_SECONDS:
            self.pending.pop(key, None)
            if self._is_positive_confirmation(text):
                return ActionResult(pending.action_id, "Esa confirmacion ya expiro. Dime nuevamente que quieres abrir o cerrar.", "local_action_pending", "warning")
            pending = None
        if pending is not None:
            if self._is_positive_confirmation(text):
                self.pending.pop(key, None)
                return execute_action(ActionDecision(pending.action_id, 1.0, False, "confirmation"), force=True)
            if self._is_negative_confirmation(text):
                self.pending.pop(key, None)
                reply = "Entendido, no la cerrare." if pending.action_type == "close" else "Entendido, no ejecutare esa accion."
                return ActionResult(pending.action_id, reply, "local_action_pending", "warning", action_type=pending.action_type, reason="cancelled")
            self.pending.pop(key, None)
        if self._is_positive_confirmation(text) or self._is_negative_confirmation(text):
            return None
        if is_media_negation(normalize_action_command(text)):
            return ActionResult("none", "Entendido, no cambiare la reproduccion.", "media_control_action", "warning", action_type="media_control", reason="cancelled")
        normalized_text = normalize_action_command(text)
        explicit_action_intent = has_explicit_action_intent(normalized_text)
        if not explicit_action_intent:
            logger.info("Action routing normalized_text=%r explicit_action_intent=false selected_route=chat rejection_reason=no_explicit_action_verb", normalized_text)
            return None
        logger.info("Action routing normalized_text=%r explicit_action_intent=true", normalized_text)
        special = unsupported_tab_request(normalized_text)
        if special is not None:
            return special
        blocked = blocked_action_request(normalized_text)
        if blocked is not None:
            return blocked
        if search_without_query(normalized_text):
            return ActionResult("search_web", "Que quieres que busque?", "web_search_action", "warning")
        has_percentage = bool(re.search(r"\d+\s*%", text) or re.search(r"\d+\s+por ciento", normalized_text))
        if is_player_volume_percentage_request(normalized_text):
            return ActionResult("volume_up", "Todavia no tengo conectado el volumen interno de Spotify.", "media_control_action", "warning", action_type="media_control", reason="unsupported_spotify_volume")
        if has_percentage and "volumen" in normalized_text:
            return ActionResult("volume_up", "Todavia no puedo fijar un porcentaje exacto de Windows. Puedo subir o bajar el volumen.", "media_control_action", "warning", action_type="media_control", reason="unsupported_volume_percentage")
        if is_ambiguous_volume_request(normalized_text):
            return ActionResult("volume_up", "Quieres bajar el volumen de Windows o el de Spotify?", "media_control_action", "warning", action_type="media_control", reason="ambiguous_volume")
        if is_player_volume_request(normalized_text):
            return ActionResult("volume_up", "Todavia no tengo conectado el volumen interno de Spotify. Puedo ajustar el volumen de Windows.", "media_control_action", "warning", action_type="media_control", reason="unsupported_spotify_volume")
        search_decision = extract_search_decision(normalized_text)
        if search_decision is not None:
            logger.info("Action routing normalized_text=%r explicit_action_intent=true selected_route=search matched_action=%s match_source=%s confidence=%.2f", normalized_text, search_decision.action_id, search_decision.source, search_decision.confidence)
            if gaming_mode:
                return self._save_gaming_confirmation(key, text, search_decision, now)
            return execute_action(search_decision)
        decision = match_deterministic(normalized_text)
        if decision is None and not is_blocked_request(normalized_text) and not is_explanatory_request(normalized_text) and self.ollama.is_configured():
            decision = await self._classify_with_ollama(normalized_text)
        if decision is not None and decision.source == "ollama":
            if decision.confidence < 0.90:
                logger.info("Action routing normalized_text=%r selected_route=chat rejection_reason=low_ollama_confidence confidence=%.2f", normalized_text, decision.confidence)
                decision = None
            elif not decision.action_id.startswith("search_") and not has_action_target(normalized_text, decision.action_id):
                logger.info("Action routing normalized_text=%r selected_route=chat rejection_reason=missing_action_target matched_action=%s", normalized_text, decision.action_id)
                decision = None
        if decision is None or decision.action_id == "none" or decision.confidence < 0.40:
            logger.info("Action routing normalized_text=%r explicit_action_intent=true selected_route=warning rejection_reason=no_valid_action", normalized_text)
            return ActionResult(
                "none",
                "No reconoci bien la accion. Prueba diciendo: abre Spotify.",
                "local_action",
                "warning",
                action_type="local_action",
                reason="unrecognized_action",
            )
        logger.info("Action routing normalized_text=%r explicit_action_intent=true selected_route=local_action matched_action=%s match_source=%s confidence=%.2f", normalized_text, decision.action_id, decision.source, decision.confidence)
        if decision.action_id.startswith("close_"):
            result = confirmation_result(decision)
            self._save_pending(key, text, decision, result, now)
            return result
        if decision.confidence < 0.80 or decision.needs_confirmation:
            result = confirmation_result(decision)
            self._save_pending(key, text, decision, result, now)
            return result
        if gaming_mode and (decision.action_id.startswith("open_") or decision.action_id.startswith("search_")):
            return self._save_gaming_confirmation(key, normalized_text, decision, now)
        result = execute_action(decision, request_other_instance=requests_other_instance(normalized_text))
        if result.requires_confirmation:
            self._save_pending(key, text, decision, result, now)
        return result

    def _save_gaming_confirmation(self, key: str, text: str, decision: ActionDecision, now: float) -> ActionResult:
        result = ActionResult(
            decision.action_id,
            "Esa accion puede cambiar el foco. Quieres que la ejecute?",
            "local_action_pending",
            "warning",
            True,
            "open_again",
            "gaming_focus_confirmation",
        )
        self._save_pending(key, text, decision, result, now)
        return result

    def _save_pending(self, key: str, text: str, decision: ActionDecision, result: ActionResult, now: float) -> None:
        self.pending[key] = PendingLocalAction(decision.action_id, result.action_type, ACTION_LABELS[decision.action_id], now, text, decision.confidence, result.reason)

    async def _classify_with_ollama(self, text: str) -> ActionDecision | None:
        try:
            response = await self.ollama.chat(ChatRequest(messages=[ChatMessage(role="system", content=ACTION_CLASSIFIER_PROMPT), ChatMessage(role="user", content=text)]))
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
        cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.IGNORECASE | re.DOTALL).strip().replace("```json", "").replace("```", "").strip()
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if not match: return None
            try: payload = json.loads(match.group(0))
            except json.JSONDecodeError: return None
        if not isinstance(payload, dict): return None
        action_id = payload.get("action_id")
        if action_id != "none" and action_id not in ALLOWED_ACTIONS: return None
        try: confidence = float(payload.get("confidence", 0.0))
        except (TypeError, ValueError): return None
        if not 0.0 <= confidence <= 1.0: return None
        query = payload.get("query")
        safe_query = query.strip()[:200] if isinstance(query, str) else None
        return ActionDecision(action_id if isinstance(action_id, str) else "none", confidence, payload.get("needs_confirmation") is True, "ollama", safe_query)
