import asyncio

from services.api.app.actions.windows_media_sessions import execute_media_session_action, normalize_executor_target, select_media_session


class PlaybackInfo:
    def __init__(self, status):
        self.playback_status = status


class Properties:
    title = "Track"
    artist = "Artist"


class FakeSession:
    def __init__(self, source, status="playing"):
        self.source_app_user_model_id = source
        self.status = status

    def get_playback_info(self):
        return PlaybackInfo(self.status)

    async def try_get_media_properties_async(self):
        return Properties()

    async def try_pause_async(self):
        self.status = "paused"
        return True


class FakeManager:
    def __init__(self, sessions):
        self.sessions = sessions

    def get_sessions(self):
        return self.sessions

    def get_current_session(self):
        return self.sessions[0] if self.sessions else None


def test_select_explicit_spotify_does_not_choose_chrome():
    spotify = FakeSession("SpotifyAB.SpotifyMusic_zpdnekdrzrea0!App", "paused")
    chrome = FakeSession("Chrome", "playing")

    assert select_media_session([chrome, spotify], chrome, "spotify") is spotify


def test_pause_is_confirmed_after_gsmtc_state_change():
    session = FakeSession("Spotify", "playing")
    result = asyncio.run(execute_media_session_action("media_pause", manager_factory=lambda: FakeManager([session])))

    assert result.status == "confirmed"
    assert result.confirmed is True
    assert result.executor == "gsmtc"
    assert result.after_state == "paused"


def test_generic_no_session_uses_single_unconfirmed_fallback():
    calls = []
    result = asyncio.run(execute_media_session_action("media_pause", manager_factory=lambda: FakeManager([]), fallback_sender=lambda action: calls.append(action) or type("R", (), {"success": True})()))

    assert result.status == "sent_unconfirmed"
    assert result.confirmed is False
    assert calls == ["media_pause"]


def test_active_media_normalizes_to_generic_selection():
    assert normalize_executor_target("active_media") is None
    session = FakeSession("Spotify", "playing")
    result = asyncio.run(execute_media_session_action("media_pause", "active_media", manager_factory=lambda: FakeManager([session])))

    assert result.status == "confirmed"
    assert result.target == "Spotify"


def test_active_media_without_sessions_has_generic_error():
    result = asyncio.run(execute_media_session_action("media_pause", "active_media", manager_factory=lambda: FakeManager([])))

    assert result.error_code == "no_media_session"
    assert "Spotify" not in result.user_message


def test_explicit_spotify_without_sessions_has_spotify_error():
    result = asyncio.run(execute_media_session_action("media_pause", "spotify", manager_factory=lambda: FakeManager([])))

    assert result.error_code == "no_session_for_target"
    assert "Spotify" in result.user_message
