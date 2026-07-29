"""Best-effort GSMTC transport controls with honest post-command status."""

import asyncio
import importlib
import inspect
import logging
import platform
from collections.abc import Callable, Iterable
from typing import Any

from services.api.app.models import ActionExecutionResult

logger = logging.getLogger(__name__)

try:  # WinRT is optional so the API can import on non-Windows hosts.
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
except (ImportError, ModuleNotFoundError):  # pragma: no cover - platform dependent
    GlobalSystemMediaTransportControlsSessionManager = None

TRANSPORT_ACTIONS = {"media_pause", "media_play", "media_next", "media_previous", "media_stop"}
ALLOWED_EXPLICIT_MEDIA_TARGETS = {"spotify", "youtube_music"}
PLAYING_STATES = {"playing", "playbackstatus.playing"}
PAUSED_STATES = {"paused", "playbackstatus.paused"}
STOPPED_STATES = {"stopped", "closed", "playbackstatus.stopped", "playbackstatus.closed"}
WINRT_REQUIRED_MODULES = (
    "winrt.windows.foundation",
    "winrt.windows.foundation.collections",
    "winrt.windows.media.control",
)


def check_winrt_dependencies() -> tuple[bool, list[str]]:
    if platform.system() != "Windows":
        return False, ["unsupported_platform"]
    missing: list[str] = []
    for module_name in WINRT_REQUIRED_MODULES:
        try:
            importlib.import_module(module_name)
        except (ImportError, ModuleNotFoundError):
            missing.append(module_name)
    return not missing, missing


def _state(value: Any) -> str | None:
    if value is None:
        return None
    name = getattr(value, "name", None)
    raw = name if isinstance(name, str) else str(value)
    return raw.lower().replace(" ", "_")


def _source_id(session: Any) -> str:
    value = getattr(session, "source_app_user_model_id", None)
    return str(value or "").lower()


def normalize_executor_target(target: str | None) -> str | None:
    """Convert the symbolic active-media target at the executor boundary."""
    normalized = (target or "").strip().lower()
    if not normalized or normalized == "active_media":
        return None
    if normalized in ALLOWED_EXPLICIT_MEDIA_TARGETS:
        return normalized
    raise ValueError("unsupported_media_target")


def _display_target(session: Any, preferred_target: str | None) -> str:
    source = _source_id(session)
    if "spotify" in source:
        return "Spotify"
    if "youtube" in source:
        return "YouTube Music"
    if preferred_target == "spotify":
        return "Spotify"
    if preferred_target == "youtube_music":
        return "YouTube Music"
    return "Reproducción activa"


def _playback_state(session: Any) -> str | None:
    try:
        info = session.get_playback_info()
    except Exception:
        return None
    return _state(getattr(info, "playback_status", info))


def select_media_session(sessions: Iterable[Any], current_session: Any = None, preferred_target: str | None = None) -> Any | None:
    """Select a session without guessing across explicit targets."""
    candidates = list(sessions)
    if preferred_target:
        target = preferred_target.lower()
        return next((session for session in candidates if target in _source_id(session)), None)

    current_is_playing = current_session is not None and _playback_state(current_session) in PLAYING_STATES
    if current_is_playing:
        return current_session
    playing = [session for session in candidates if _playback_state(session) in PLAYING_STATES]
    if len(playing) == 1:
        return playing[0]
    if len(playing) > 1:
        return None
    return candidates[0] if len(candidates) == 1 else None


def _selection_error(sessions: list[Any], current_session: Any, preferred_target: str | None) -> str:
    if preferred_target and not any(preferred_target.lower() in _source_id(session) for session in sessions):
        return "no_session_for_target"
    if len([session for session in sessions if _playback_state(session) in PLAYING_STATES]) > 1 and not (_playback_state(current_session) in PLAYING_STATES if current_session else False):
        return "ambiguous_session"
    return "no_media_session"


async def _maybe_await(value: Any) -> Any:
    return await value if inspect.isawaitable(value) else value


async def _request_manager(manager_factory: Callable[[], Any] | None) -> Any:
    if manager_factory is not None:
        return await _maybe_await(manager_factory())
    if GlobalSystemMediaTransportControlsSessionManager is None:
        return None
    return await _maybe_await(GlobalSystemMediaTransportControlsSessionManager.request_async())


async def _sessions_and_current(manager: Any) -> tuple[list[Any], Any]:
    sessions_method = getattr(manager, "get_sessions", None) or getattr(manager, "get_sessions_async", None)
    sessions = await _maybe_await(sessions_method()) if sessions_method else []
    current_method = getattr(manager, "get_current_session", None)
    current = await _maybe_await(current_method()) if current_method else None
    return list(sessions or []), current


async def _media_properties(session: Any) -> tuple[str | None, str | None]:
    method = getattr(session, "try_get_media_properties_async", None)
    if method is None:
        return None, None
    try:
        properties = await _maybe_await(method())
        return getattr(properties, "title", None), getattr(properties, "artist", None)
    except Exception:
        return None, None


async def _invoke_transport(session: Any, action_id: str) -> bool:
    method_name = {
        "media_pause": "try_pause_async",
        "media_play": "try_play_async",
        "media_next": "try_skip_next_async",
        "media_previous": "try_skip_previous_async",
        "media_stop": "try_stop_async",
    }[action_id]
    method = getattr(session, method_name, None)
    if method is None:
        return False
    result = await _maybe_await(method())
    return result is not False


def _confirmed_state(action_id: str, state: str | None) -> bool:
    if action_id == "media_pause":
        return state in PAUSED_STATES
    if action_id == "media_play":
        return state in PLAYING_STATES
    if action_id == "media_stop":
        return state in STOPPED_STATES
    return False


def _copy_for_status(action_id: str, target: str | None, status: str, *, attempted: bool, sent: bool, confirmed: bool, executor: str, before_state: str | None = None, after_state: str | None = None, error_code: str | None = None, user_message: str, technical_message: str | None = None, metadata: dict[str, object] | None = None) -> ActionExecutionResult:
    return ActionExecutionResult(
        action_id=action_id,
        status=status,
        attempted=attempted,
        sent=sent,
        confirmed=confirmed,
        target=target,
        executor=executor,
        before_state=before_state,
        after_state=after_state,
        error_code=error_code,
        user_message=user_message,
        technical_message=technical_message,
        metadata=metadata or {},
    )


async def execute_media_session_action(
    action_id: str,
    preferred_target: str | None = None,
    *,
    manager_factory: Callable[[], Any] | None = None,
    fallback_sender: Callable[[str], Any] | None = None,
    timeout_seconds: float = 1.0,
) -> ActionExecutionResult:
    if action_id not in TRANSPORT_ACTIONS:
        return _copy_for_status(action_id, preferred_target, "unsupported", attempted=False, sent=False, confirmed=False, executor="none", error_code="unsupported_command", user_message="No puedo controlar esa reproduccion.")
    symbolic_active_target = (preferred_target or "").strip().lower() == "active_media"
    try:
        executor_target = normalize_executor_target(preferred_target)
    except ValueError:
        return _copy_for_status(action_id, preferred_target, "rejected", attempted=False, sent=False, confirmed=False, executor="none", error_code="unsupported_media_target", user_message="No puedo controlar ese destino multimedia.")
    if manager_factory is None:
        dependencies_ok, missing_modules = check_winrt_dependencies()
        if not dependencies_ok:
            error_code = missing_modules[0] if missing_modules == ["unsupported_platform"] else "winrt_dependency_missing"
            return _fallback_or_unsupported(action_id, executor_target, fallback_sender, error_code, missing_modules)
    try:
        try:
            manager = await asyncio.wait_for(_request_manager(manager_factory), timeout=timeout_seconds)
        except asyncio.TimeoutError:
            return _fallback_or_unsupported(action_id, executor_target, fallback_sender, "manager_request_failed", ["manager_request_timeout"])
        except Exception:
            return _fallback_or_unsupported(action_id, executor_target, fallback_sender, "manager_request_failed", ["manager_request_failed"])
        if manager is None:
            return _fallback_or_unsupported(action_id, executor_target, fallback_sender, "manager_request_failed", ["manager_unavailable"])
        sessions, current = await asyncio.wait_for(_sessions_and_current(manager), timeout=timeout_seconds)
        session = select_media_session(sessions, current, executor_target)
        if session is None:
            code = _selection_error(sessions, current, executor_target)
            if code == "no_media_session" and executor_target is None:
                if symbolic_active_target:
                    return _copy_for_status(action_id, None, "failed", attempted=False, sent=False, confirmed=False, executor="none", error_code=code, user_message="No encontre una sesion multimedia que controlar.", metadata={"display_target": "No encontrado"})
                return _fallback_or_unsupported(action_id, executor_target, fallback_sender, code)
            message = "No encontre una sesion activa de Spotify." if code == "no_session_for_target" else "Encontre mas de una reproduccion activa. Cual quieres controlar?" if code == "ambiguous_session" else "No encontre una sesion multimedia que controlar."
            return _copy_for_status(action_id, executor_target, "failed", attempted=False, sent=False, confirmed=False, executor="none", error_code=code, user_message=message, metadata={"display_target": "No encontrado" if executor_target is None else executor_target})
        before_state = _playback_state(session)
        before_title, before_artist = await _media_properties(session)
        sent = await asyncio.wait_for(_invoke_transport(session, action_id), timeout=timeout_seconds)
        if not sent:
            return _copy_for_status(action_id, executor_target, "failed", attempted=True, sent=False, confirmed=False, executor="gsmtc", before_state=before_state, error_code="command_rejected", user_message="No pude controlar la reproduccion.")
        after_state = before_state
        after_title, after_artist = before_title, before_artist
        for _ in range(4):
            await asyncio.sleep(0.12)
            after_state = _playback_state(session)
            after_title, after_artist = await _media_properties(session)
            if _confirmed_state(action_id, after_state) or (action_id in {"media_next", "media_previous"} and (after_title, after_artist) != (before_title, before_artist)):
                break
        confirmed = _confirmed_state(action_id, after_state) or (action_id in {"media_next", "media_previous"} and (after_title, after_artist) != (before_title, before_artist))
        if confirmed:
            message = {"media_pause": "Listo, pause la reproduccion.", "media_play": "Listo, reanude la reproduccion.", "media_next": "Listo, cambie a la siguiente cancion.", "media_previous": "Listo, volvi a la cancion anterior.", "media_stop": "Listo, detuve la reproduccion."}[action_id]
            return _copy_for_status(action_id, _display_target(session, executor_target), "confirmed", attempted=True, sent=True, confirmed=True, executor="gsmtc", before_state=before_state, after_state=after_state, user_message=message, metadata={"before_title": before_title, "after_title": after_title})
        return _copy_for_status(action_id, preferred_target, "sent_unconfirmed", attempted=True, sent=True, confirmed=False, executor="gsmtc", before_state=before_state, after_state=after_state, error_code="verification_timeout", user_message="Envié la orden, pero no pude confirmar el estado de la reproduccion.")
    except asyncio.TimeoutError:
        return _copy_for_status(action_id, preferred_target, "failed", attempted=True, sent=False, confirmed=False, executor="gsmtc", error_code="command_timeout", user_message="No pude controlar la reproduccion.")
    except Exception as error:
        logger.info("GSMTC media action failed action_id=%s error_type=%s", action_id, type(error).__name__)
        return _copy_for_status(action_id, preferred_target, "failed", attempted=True, sent=False, confirmed=False, executor="gsmtc", error_code="unexpected_media_error", user_message="No pude controlar la reproduccion.")


def _fallback_or_unsupported(action_id: str, target: str | None, fallback_sender: Callable[[str], Any] | None, error_code: str, technical_parts: list[str] | None = None) -> ActionExecutionResult:
    technical_message = "; ".join(technical_parts or []) or None
    if target:
        return _copy_for_status(action_id, target, "failed", attempted=False, sent=False, confirmed=False, executor="none", error_code="no_session_for_target", user_message="No encontre una sesion activa de Spotify.", technical_message=technical_message)
    if fallback_sender is None:
        from services.api.app.actions.windows_media_controls import send_media_command
        fallback_sender = send_media_command
    try:
        result = fallback_sender(action_id)
        if not getattr(result, "success", False):
            return _copy_for_status(action_id, None, "failed", attempted=True, sent=False, confirmed=False, executor="wm_appcommand", error_code=error_code, user_message="No pude controlar la reproduccion.", technical_message=technical_message)
        return _copy_for_status(action_id, None, "sent_unconfirmed", attempted=True, sent=True, confirmed=False, executor="wm_appcommand", error_code="verification_unavailable", user_message="Envié la orden, pero no pude confirmar el estado de la reproduccion.")
    except Exception:
        return _copy_for_status(action_id, None, "failed", attempted=True, sent=False, confirmed=False, executor="wm_appcommand", error_code=error_code, user_message="No pude controlar la reproduccion.", technical_message=technical_message)
