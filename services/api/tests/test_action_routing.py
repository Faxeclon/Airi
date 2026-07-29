import asyncio

import pytest

from services.api.app.actions.action_router import ActionRouter
from services.api.app.actions.local_actions import DIRECT_MEDIA_COMMANDS, has_direct_media_command, has_explicit_action_intent, is_ambiguous_volume_request, is_player_volume_request, match_deterministic, normalize_action_command


@pytest.mark.parametrize(
    ("text", "action_id"),
    [
        ("pausa la musica", "media_pause"),
        ("pause la musica", "media_pause"),
        ("reanuda la musica", "media_play"),
        ("reanude la musica", "media_play"),
        ("siguiente cancion", "media_next"),
        ("cancion anterior", "media_previous"),
        ("sube el volumen", "volume_up"),
        ("suba el volumen", "volume_up"),
        ("baja un poco el volumen", "volume_down"),
        ("baje el volumen", "volume_down"),
        ("Abra Spotify", "open_spotify"),
        ("Airi, abra Spotify", "open_spotify"),
        ("por favor abre Spotify", "open_spotify"),
        ("abre Spotify por favor", "open_spotify"),
        ("porfa abre Spotify", "open_spotify"),
        ("ranude la musica", "media_play"),
        ("dale play a la musica", "media_play"),
        ("pon play", "media_play"),
        ("dale pausa a la musica", "media_pause"),
        ("sube el volumen de Windows", "volume_up"),
        ("baja el volumen del sistema", "volume_down"),
    ],
)
def test_media_commands_match_deterministically(text: str, action_id: str):
    assert has_explicit_action_intent(text)
    decision = match_deterministic(text)
    assert decision is not None
    assert decision.action_id == action_id


@pytest.mark.parametrize(
    "text",
    [
        "no pauses la musica",
        "explicame como subir el volumen",
        "el siguiente paso",
        "pausa la tarea",
        "baja el archivo",
        "por favor no abras Spotify",
        "no abras Spotify por favor",
        "por favor explicame como abrir Spotify",
        "que significa darle play",
        "no le des play",
        "por que no funciona el play",
        "cual es la siguiente cancion",
        "No abra Spotify",
        "Explicame como abrir Spotify",
        "el volumen de ventas sube",
        "por que sube el volumen",
        "baja el archivo",
    ],
)
def test_ambiguous_or_conversational_text_does_not_match_media_action(text: str):
    assert not has_explicit_action_intent(text)
    assert match_deterministic(text) is None


def test_courtesy_and_imperative_normalization():
    assert normalize_action_command("Airi, por favor abre Spotify") == "abre spotify"
    assert normalize_action_command("oye Airi, abre Spotify por favor") == "abre spotify"
    assert normalize_action_command("por favor no abras Spotify") == "no abras spotify"
    assert normalize_action_command("ranude la musica") == "reanuda la musica"
    assert normalize_action_command("ranude la tarea") == "ranude la tarea"


@pytest.mark.parametrize(
    ("text", "action_id"),
    [
        ("pon play", "media_play"),
        ("dale play", "media_play"),
        ("pon pausa", "media_pause"),
        ("dale pausa", "media_pause"),
        ("Airi, por favor pon play", "media_play"),
        ("pon play por favor", "media_play"),
    ],
)
def test_direct_media_commands_match_deterministically(text, action_id):
    normalized = normalize_action_command(text)
    assert has_direct_media_command(normalized)
    assert has_explicit_action_intent(text)
    decision = match_deterministic(text)
    assert decision is not None
    assert decision.action_id == action_id
    assert decision.confidence == 1.0
    assert not decision.needs_confirmation


@pytest.mark.parametrize(
    "text",
    [
        "no pongas play",
        "no le des play",
        "que significa play",
        "explicame como darle play",
        "el boton play esta roto",
        "por que no funciona play",
        "pon play cuando termine",
    ],
)
def test_direct_media_false_positives_do_not_execute(text):
    assert not has_explicit_action_intent(text)
    assert match_deterministic(text) is None


def test_direct_media_command_contract():
    for text, expected_action in DIRECT_MEDIA_COMMANDS.items():
        normalized = normalize_action_command(text)
        assert has_direct_media_command(normalized)
        assert has_explicit_action_intent(text)
        decision = match_deterministic(text)
        assert decision is not None
        assert decision.action_id == expected_action
        assert decision.source == "deterministic"
        assert decision.confidence == 1.0
        assert decision.needs_confirmation is False


def test_player_volume_is_controlled_but_not_system_volume():
    for text in ("sube el volumen de Spotify", "sube el volumen de la cancion", "baja el volumen del reproductor", "pon Spotify al 50 por ciento"):
        assert is_player_volume_request(text) or text.startswith("pon Spotify")
        assert has_explicit_action_intent(text)
        assert match_deterministic(text) is None
    assert match_deterministic("sube el volumen") is not None


def test_ambiguous_music_volume_does_not_change_system_volume():
    assert is_ambiguous_volume_request("baja la musica")
    assert has_explicit_action_intent("baja la musica")
    assert match_deterministic("baja la musica") is None


def test_ambiguous_volume_routes_to_clarification_without_win32(monkeypatch):
    from services.api.app.actions import local_actions

    calls = []
    monkeypatch.setattr(local_actions, "send_media_command", lambda *args, **kwargs: calls.append((args, kwargs)))
    result = asyncio.run(ActionRouter(OfflineOllama()).resolve("baja la musica"))

    assert result is not None
    assert result.reason == "ambiguous_volume"
    assert "Windows" in result.reply
    assert calls == []


class OfflineOllama:
    def is_configured(self):
        return False


def test_unsupported_player_volume_returns_controlled_warning_without_llm():
    result = asyncio.run(ActionRouter(OfflineOllama()).resolve("haz que Spotify suene mas fuerte"))

    assert result is not None
    assert result.reason == "unsupported_spotify_volume"
    assert result.avatar_state == "warning"
    assert result.provider_used == "media_control_action"
