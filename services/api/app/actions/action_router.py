import json
import re
from dataclasses import dataclass

from services.api.app.adapters.ollama import OllamaRuntimeError, OllamaRuntimeProvider
from services.api.app.actions.local_actions import (
    ALLOWED_ACTIONS,
    ActionDecision,
    ActionResult,
    confirmation_result,
    execute_action,
    is_blocked_request,
    match_deterministic,
)
from services.api.app.models import ChatMessage, ChatRequest

ACTION_CLASSIFIER_PROMPT = """Clasifica si el usuario pide una acción local permitida.
Devuelve solo JSON válido, sin markdown ni texto adicional.
No expliques. No inventes action_id. Si no estás seguro, usa none.
Si hay negación, usa none. No incluyas comandos del sistema.
Acciones permitidas: open_vscode, open_spotify, open_youtube, open_youtube_music, open_chrome, open_airi_folder, none.
Formato exacto: {\"action_id\":\"none\",\"confidence\":0.0,\"needs_confirmation\":false,\"reason\":\"\"}
"""


@dataclass(frozen=True)
class ActionRouter:
    ollama: OllamaRuntimeProvider

    async def resolve(self, text: str) -> ActionResult | None:
        deterministic = match_deterministic(text)
        if deterministic is not None:
            return execute_action(deterministic)
        if is_blocked_request(text) or not self.ollama.is_configured():
            return None

        try:
            response = await self.ollama.chat(
                ChatRequest(
                    messages=[
                        ChatMessage(role="system", content=ACTION_CLASSIFIER_PROMPT),
                        ChatMessage(role="user", content=text),
                    ]
                )
            )
            raw = response["content"]
        except Exception:
            return None

        decision = self._parse_decision(raw)
        if decision is None or decision.action_id == "none" or decision.confidence < 0.65:
            return None
        if decision.confidence < 0.85 or decision.needs_confirmation:
            return confirmation_result(decision)
        return execute_action(decision)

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