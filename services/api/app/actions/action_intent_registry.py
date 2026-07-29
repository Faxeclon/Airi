"""Closed registry mapping semantic intents to executable local actions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ActionIntentSpec:
    action_id: str
    targets: frozenset[str]
    confirmation: bool = False


ACTION_INTENT_REGISTRY: dict[str, ActionIntentSpec] = {
    "media.pause": ActionIntentSpec("media_pause", frozenset({"active_media", "spotify", "youtube_music"})),
    "media.play": ActionIntentSpec("media_play", frozenset({"active_media", "spotify", "youtube_music"})),
    "media.next": ActionIntentSpec("media_next", frozenset({"active_media", "spotify", "youtube_music"})),
    "media.previous": ActionIntentSpec("media_previous", frozenset({"active_media", "spotify", "youtube_music"})),
    "media.stop": ActionIntentSpec("media_stop", frozenset({"active_media", "spotify", "youtube_music"})),
    "system.volume_up": ActionIntentSpec("volume_up", frozenset({"windows"})),
    "system.volume_down": ActionIntentSpec("volume_down", frozenset({"windows"})),
    "system.volume_mute": ActionIntentSpec("volume_mute", frozenset({"windows"})),
    "app.open": ActionIntentSpec("open_app", frozenset({"vscode", "spotify", "youtube", "youtube_music", "chrome", "airi_folder", "discord", "whatsapp", "steam"}), True),
    "app.close": ActionIntentSpec("close_app", frozenset({"vscode", "spotify", "discord", "whatsapp", "steam", "chrome"}), True),
}

APP_ACTIONS: dict[tuple[str, str], str] = {
    ("app.open", "vscode"): "open_vscode",
    ("app.open", "spotify"): "open_spotify",
    ("app.open", "youtube"): "open_youtube",
    ("app.open", "youtube_music"): "open_youtube_music",
    ("app.open", "chrome"): "open_chrome",
    ("app.open", "airi_folder"): "open_airi_folder",
    ("app.open", "discord"): "open_discord",
    ("app.open", "whatsapp"): "open_whatsapp",
    ("app.open", "steam"): "open_steam",
    ("app.close", "vscode"): "close_vscode",
    ("app.close", "spotify"): "close_spotify",
    ("app.close", "discord"): "close_discord",
    ("app.close", "whatsapp"): "close_whatsapp",
    ("app.close", "steam"): "close_steam",
    ("app.close", "chrome"): "close_chrome",
}


def get_action_spec(intent: str | None) -> ActionIntentSpec | None:
    return ACTION_INTENT_REGISTRY.get(intent or "")


def action_id_for_intent(intent: str, target: str | None) -> str | None:
    spec = get_action_spec(intent)
    if spec is None or target not in spec.targets:
        return None
    return APP_ACTIONS.get((intent, target), spec.action_id)
