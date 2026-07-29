import asyncio
import pytest
from pydantic import ValidationError

from services.api.app.actions.action_intent_registry import action_id_for_intent
from services.api.app.actions.action_router import ActionRouter
from services.api.app.services.semantic_action_router import (
    SemanticActionRouter,
    SemanticClassification,
    SemanticRouterError,
    looks_like_local_action_request,
    is_compound_action_request,
)


@pytest.mark.parametrize("text", [
    "pon en pausa la cancion", "pon un pausa la cancion", "ponen pausa la cancion",
    "pausa lo que esta sonando", "deten la reproduccion un momento", "haz que deje de sonar",
])
def test_local_action_candidate_accepts_stt_media_variants(text):
    assert looks_like_local_action_request(text)


@pytest.mark.parametrize("text", [
    "por que se pauso la cancion", "explicame como pausar Spotify", "no pauses la musica",
    "pausa cuando termine la partida", "pausa en cinco minutos",
])
def test_local_action_candidate_rejects_question_negation_and_temporal_requests(text):
    assert not looks_like_local_action_request(text)


def test_semantic_schema_rejects_extra_fields_and_invalid_confidence():
    with pytest.raises(ValidationError):
        SemanticClassification.model_validate({"route": "action", "intent": "media.pause", "target": "spotify", "confidence": 0.96, "unexpected": True})
    with pytest.raises(ValidationError):
        SemanticClassification.model_validate({"route": "action", "intent": "media.pause", "target": "spotify", "confidence": 1.2})


def test_semantic_registry_validates_target_and_maps_media_pause():
    classification = SemanticClassification(route="action", intent="media.pause", target="spotify", confidence=0.96)
    SemanticActionRouter.validate_classification(classification)
    assert action_id_for_intent(classification.intent, classification.target) == "media_pause"


def test_semantic_registry_rejects_incompatible_target():
    classification = SemanticClassification(route="action", intent="media.pause", target="windows", confidence=0.96)
    with pytest.raises(SemanticRouterError):
        SemanticActionRouter.validate_classification(classification)


def test_active_media_is_generic_executor_target():
    from services.api.app.actions.windows_media_sessions import normalize_executor_target

    assert normalize_executor_target("active_media") is None
    assert normalize_executor_target(None) is None
    assert normalize_executor_target("spotify") == "spotify"
    assert normalize_executor_target("youtube_music") == "youtube_music"
    with pytest.raises(ValueError):
        normalize_executor_target("active_media.exe")


@pytest.mark.parametrize("text", [
    "abre Spotify y pausa la musica",
    "pausa la musica y abre Spotify",
    "sube el volumen y cambia de cancion",
])
def test_compound_actions_are_detected_before_execution(text):
    assert is_compound_action_request(text)


def test_simple_media_phrase_is_not_compound():
    assert not is_compound_action_request("pausa musica y audio")


class FakeSemanticRouter:
    enabled = True

    async def classify(self, _text):
        return SemanticClassification(route="action", intent="media.pause", target="active_media", confidence=0.96)


class OfflineOllama:
    def is_configured(self):
        return False


def test_deterministic_miss_reaches_semantic_router_once():
    router = ActionRouter(OfflineOllama(), semantic_router=FakeSemanticRouter())
    decision, metadata = asyncio.run(router._resolve_semantic("haz que deje de sonar"))

    assert decision.action_id == "media_pause"
    assert decision.target == "active_media"
    assert metadata["semantic_route"] == "action"


def test_semantic_action_reaches_executor_with_generic_target(monkeypatch):
    import services.api.app.actions.action_router as action_router_module
    from services.api.app.models import ActionExecutionResult

    received = []

    async def fake_executor(action_id, preferred_target):
        received.append((action_id, preferred_target))
        return ActionExecutionResult(
            action_id=action_id,
            status="confirmed",
            attempted=True,
            sent=True,
            confirmed=True,
            target="Spotify",
            executor="gsmtc",
            user_message="Listo.",
        )

    monkeypatch.setattr(action_router_module, "execute_media_session_action", fake_executor)
    router = ActionRouter(OfflineOllama(), semantic_router=FakeSemanticRouter())
    result = asyncio.run(router.resolve("haz que deje de sonar"))

    assert received == [("media_pause", None)]
    assert result.provider_used == "semantic_action_ollama"
    assert result.execution is not None and result.execution.confirmed is True


def test_compound_request_returns_controlled_plan_without_executor():
    router = ActionRouter(OfflineOllama(), semantic_router=FakeSemanticRouter())
    result = asyncio.run(router.resolve("abre Spotify y pausa la musica"))

    assert result.provider_used == "controlled_clarification"
    assert result.reason == "plan_not_implemented"
    assert result.execution is None
    assert result.metadata["semantic_route"] == "plan"
