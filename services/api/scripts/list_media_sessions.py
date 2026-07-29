"""Read-only GSMTC session diagnostic for Windows development."""

import asyncio
import platform
import sys

from services.api.app.actions.windows_media_sessions import check_winrt_dependencies


def _print_missing(modules: list[str]) -> int:
    print("Media session diagnostic failed.")
    print("Missing WinRT modules:")
    for module in modules:
        print(f"- {module}")
    print("\nInstall the backend dependencies with:")
    print(".\\.venv\\Scripts\\python.exe -m pip install -r requirements-dev.txt")
    return 1


async def main() -> int:
    if platform.system() != "Windows":
        print("Media session diagnostic failed.")
        print("Reason: unsupported_platform")
        return 1
    dependencies_ok, missing = check_winrt_dependencies()
    if not dependencies_ok:
        return _print_missing(missing)
    try:
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
        manager = await GlobalSystemMediaTransportControlsSessionManager.request_async()
        sessions = list(manager.get_sessions() or [])
        current = manager.get_current_session()
    except Exception:
        print("Media session diagnostic failed.")
        print("Reason: manager_request_failed")
        return 1
    if not sessions:
        print("No media sessions detected.")
        print("Open Spotify or another player, start playback, and run the diagnostic again.")
        return 0
    for session in sessions:
        try:
            info = session.get_playback_info()
            status_value = getattr(info, "playback_status", "unknown")
            status = getattr(status_value, "name", str(status_value))
            properties = await session.try_get_media_properties_async()
            is_current = session is current
            print(f"current={is_current}")
            print(f"source={getattr(session, 'source_app_user_model_id', '')}")
            print(f"status={status}")
            print(f"title={getattr(properties, 'title', '')}")
            print(f"artist={getattr(properties, 'artist', '')}")
        except Exception:
            print("Session metadata unavailable.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
