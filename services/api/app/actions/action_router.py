import json
import re
import logging
import time
import os
from dataclasses import dataclass, field

from services.api.app.adapters.ollama import OllamaRuntimeProvider
from services.api.app.actions.action_intent_registry import action_id_for_intent, get_action_spec
from services.api.app.actions.local_actions import (
    ALLOWED_ACTIONS, ACTION_LABELS, ActionDecision, ActionResult, confirmation_result,
    blocked_action_request, execute_action, extract_search_decision, is_ambiguous_volume_request, is_blocked_request, is_explanatory_request, is_media_negation, is_player_volume_percentage_request, is_player_volume_request, match_deterministic, normalize_action_command, normalize_text, requests_other_instance,
    search_without_query, unsupported_tab_request,
)
from services.api.app.actions.local_actions import has_action_target, has_explicit_action_intent
from services.api.app.actions.windows_media_sessions import TRANSPORT_ACTIONS, execute_media_session_action, normalize_executor_target
from services.api.app.models import ActionExecutionResult, ChatMessage, ChatRequest
from services.api.app.services.semantic_action_router import SemanticActionRouter, SemanticRouterError, is_compound_action_request, looks_like_local_action_request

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
    semantic_router: SemanticActionRouter | None = None

    def __post_init__(self) -> None:
        if self.semantic_router is None:
            self.semantic_router = SemanticActionRouter(self.ollama)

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
                return await self._execute_decision(ActionDecision(pending.action_id, 1.0, False, "confirmation"), force=True)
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
        semantic_candidate = looks_like_local_action_request(normalized_text)
        if not explicit_action_intent:
            logger.info("Action routing normalized_text=%r explicit_action_intent=false semantic_router_called=true", normalized_text)
        if is_compound_action_request(normalized_text) and not is_blocked_request(normalized_text) and not is_media_negation(normalized_text):
            logger.info("Semantic routing route=plan confidence=1.00 reason=compound_request")
            return ActionResult(
                "none",
                "Entendí que quieres realizar varias acciones, pero todavía no tengo habilitada la ejecución de planes compuestos.",
                "controlled_clarification",
                "warning",
                action_type="local_action",
                reason="plan_not_implemented",
                metadata={"semantic_route": "plan", "selected_model_route": "thinking_plan", "semantic_confidence": 1.0},
            )
        logger.info("Action routing normalized_text=%r explicit_action_intent=true", normalized_text)
        special = unsupported_tab_request(normalized_text)
        if special is not None:
            return special
        blocked = blocked_action_request(normalized_text)
        if blocked is not None:
            return blocked
        if explicit_action_intent and search_without_query(normalized_text):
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
        search_decision = extract_search_decision(normalized_text) if explicit_action_intent else None
        if search_decision is not None:
            logger.info("Action routing normalized_text=%r explicit_action_intent=true selected_route=search matched_action=%s match_source=%s confidence=%.2f", normalized_text, search_decision.action_id, search_decision.source, search_decision.confidence)
            if gaming_mode:
                return self._save_gaming_confirmation(key, text, search_decision, now)
            return execute_action(search_decision)
        decision = match_deterministic(normalized_text) if explicit_action_intent else None
        semantic_metadata: dict[str, object] = {}
        if decision is None and not is_blocked_request(normalized_text) and not is_explanatory_request(normalized_text):
            semantic_result = await self._resolve_semantic(normalized_text)
            if semantic_result is not None:
                decision, semantic_metadata = semantic_result
                if decision.source in {"semantic_chat", "semantic_fresh_info"}:
                    return None
                if decision.source in {"semantic_clarification", "semantic_plan", "semantic_rejected"}:
                    return ActionResult(
                        "none",
                        "No entendí con suficiente seguridad qué acción querías realizar." if decision.source != "semantic_plan" else "Esa solicitud requiere planificación y todavía no puedo ejecutarla como un plan completo.",
                        "controlled_clarification",
                        "warning",
                        action_type="local_action",
                        reason="semantic_low_confidence" if decision.source == "semantic_clarification" else "plan_not_implemented" if decision.source == "semantic_plan" else "semantic_rejected",
                        metadata=semantic_metadata,
                    )
        if decision is None and not explicit_action_intent:
            if semantic_candidate:
                return ActionResult(
                    "none",
                    "No entendí con suficiente seguridad qué acción querías realizar.",
                    "controlled_clarification",
                    "warning",
                    action_type="local_action",
                    reason="semantic_router_unavailable",
                )
            return None
        if decision is not None and decision.source == "ollama":
            if decision.confidence < 0.90:
                logger.info("Action routing normalized_text=%r selected_route=chat rejection_reason=low_ollama_confidence confidence=%.2f", normalized_text, decision.confidence)
                decision = None
            elif not decision.action_id.startswith("search_") and decision.source != "semantic_action_ollama" and not has_action_target(normalized_text, decision.action_id):
                logger.info("Action routing normalized_text=%r selected_route=chat rejection_reason=missing_action_target matched_action=%s", normalized_text, decision.action_id)
                decision = None
        if decision is None or decision.action_id == "none" or decision.confidence < 0.40:
            logger.info("Action routing normalized_text=%r explicit_action_intent=true selected_route=warning rejection_reason=no_valid_action", normalized_text)
            return ActionResult(
                "none",
                "No entendí con suficiente seguridad qué acción querías realizar.",
                "controlled_clarification",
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
        result = await self._execute_decision(decision, request_other_instance=requests_other_instance(normalized_text))
        if semantic_metadata:
            result.metadata.update(semantic_metadata)
        if result.requires_confirmation:
            self._save_pending(key, text, decision, result, now)
        return result

    async def _resolve_semantic(self, text: str) -> tuple[ActionDecision, dict[str, object]] | None:
        if self.semantic_router is None or not self.semantic_router.enabled:
            return None
        try:
            classification = await self.semantic_router.classify(text)
        except SemanticRouterError as error:
            logger.info("Semantic routing failed code=%s", error.code)
            return None
        logger.info(
            "Semantic routing intent=%s target=%s route=%s confidence=%.2f provider=semantic_action_ollama",
            classification.intent, classification.target, classification.route, classification.confidence,
        )
        if classification.route == "chat":
            return ActionDecision("none", classification.confidence, False, "semantic_chat"), {"semantic_route": "chat", "semantic_confidence": classification.confidence}
        if classification.route == "fresh_info":
            return ActionDecision("none", classification.confidence, False, "semantic_fresh_info"), {"semantic_route": "fresh_info", "semantic_confidence": classification.confidence}
        if classification.route == "plan":
            return ActionDecision("none", classification.confidence, False, "semantic_plan"), {"semantic_route": "plan", "semantic_intent": classification.intent or "", "semantic_confidence": classification.confidence}
        if classification.route == "clarify" or classification.confidence < self._semantic_clarify_confidence():
            return ActionDecision("none", classification.confidence, False, "semantic_clarification"), {"semantic_route": "clarify", "semantic_intent": classification.intent or "", "semantic_confidence": classification.confidence}
        if classification.confidence < self._semantic_min_confidence():
            return ActionDecision("none", classification.confidence, False, "semantic_clarification"), {"semantic_route": "clarify", "semantic_intent": classification.intent or "", "semantic_confidence": classification.confidence}
        action_id = action_id_for_intent(classification.intent or "", classification.target)
        spec = get_action_spec(classification.intent)
        if action_id is None or spec is None:
            return ActionDecision("none", classification.confidence, False, "semantic_rejected"), {"semantic_route": "rejected", "semantic_intent": classification.intent or "", "semantic_confidence": classification.confidence}
        return ActionDecision(action_id, classification.confidence, classification.requires_confirmation or spec.confirmation, "semantic_action_ollama", target=classification.target), {"semantic_route": "action", "semantic_intent": classification.intent or "", "semantic_confidence": classification.confidence}

    @staticmethod
    def _semantic_min_confidence() -> float:
        try:
            return float(os.getenv("AIRI_SEMANTIC_ACTION_MIN_CONFIDENCE", "0.90"))
        except ValueError:
            return 0.90

    @staticmethod
    def _semantic_clarify_confidence() -> float:
        try:
            return float(os.getenv("AIRI_SEMANTIC_ACTION_CLARIFY_CONFIDENCE", "0.70"))
        except ValueError:
            return 0.70

    async def _execute_decision(self, decision: ActionDecision, *, force: bool = False, request_other_instance: bool = False) -> ActionResult:
        if decision.action_id in TRANSPORT_ACTIONS:
            execution = await execute_media_session_action(decision.action_id, normalize_executor_target(decision.target))
            avatar_state = "success" if execution.status == "confirmed" else "warning" if execution.status == "sent_unconfirmed" else "error"
            return ActionResult(
                decision.action_id,
                execution.user_message,
                "semantic_action_ollama" if decision.source == "semantic_action_ollama" else "media_control_action",
                avatar_state,
                action_type="media_control",
                reason=execution.error_code,
                execution=execution,
            )
        result = execute_action(decision, force=force, request_other_instance=request_other_instance)
        if decision.source == "semantic_action_ollama":
            result.provider_used = "semantic_action_ollama"
        if result.avatar_state == "success" and result.execution is None:
            result.execution = ActionExecutionResult(
                action_id=decision.action_id,
                status="confirmed",
                attempted=True,
                sent=True,
                confirmed=True,
                target=decision.target or ACTION_LABELS.get(decision.action_id),
                executor="local_process",
                user_message=result.reply,
                metadata={"source": decision.source},
            )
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
        target = payload.get("target") if isinstance(payload.get("target"), str) else None
        return ActionDecision(action_id if isinstance(action_id, str) else "none", confidence, payload.get("needs_confirmation") is True, "ollama", safe_query, target)
