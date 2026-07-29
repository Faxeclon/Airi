"""Controlled Windows multimedia commands using WM_APPCOMMAND."""

import ctypes
import os
import logging
from dataclasses import dataclass
from typing import Literal
from ctypes import wintypes

MediaCommand = Literal[
    "media_play", "media_pause", "media_play_pause", "media_next",
    "media_previous", "media_stop", "volume_up", "volume_down", "volume_mute",
]

WM_APPCOMMAND = 0x0319
SMTO_ABORTIFHUNG = 0x0002
SEND_TIMEOUT_MS = 250
APPCOMMANDS: dict[MediaCommand, int] = {
    "media_play": 46,
    "media_pause": 47,
    "media_play_pause": 14,
    "media_next": 11,
    "media_previous": 12,
    "media_stop": 13,
    "volume_mute": 8,
    "volume_down": 9,
    "volume_up": 10,
}


@dataclass(frozen=True)
class MediaCommandResult:
    success: bool
    command: str
    repeat: int
    message: str
    error: str | None = None


logger = logging.getLogger(__name__)


def send_media_command(command: MediaCommand, repeat: int = 1) -> MediaCommandResult:
    if command not in APPCOMMANDS:
        return MediaCommandResult(False, str(command), repeat, "No pude controlar la reproduccion.", "unsupported_command")
    if not isinstance(repeat, int) or not 1 <= repeat <= 10:
        return MediaCommandResult(False, command, repeat, "No pude controlar la reproduccion.", "invalid_repeat")
    if os.name != "nt":
        return MediaCommandResult(False, command, repeat, "Los controles multimedia solo estan disponibles en Windows.", "unsupported_platform")

    try:
        user32 = ctypes.windll.user32
        get_foreground = user32.GetForegroundWindow
        get_foreground.argtypes = []
        get_foreground.restype = wintypes.HWND
        send_message_timeout = user32.SendMessageTimeoutW
        send_message_timeout.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
            wintypes.UINT,
            wintypes.UINT,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        send_message_timeout.restype = ctypes.c_size_t
        foreground_hwnd = get_foreground()
        if not foreground_hwnd:
            return MediaCommandResult(False, command, repeat, "No pude controlar la reproduccion.", "no_foreground_window")
        lparam = APPCOMMANDS[command] << 16
        for index in range(repeat):
            result = ctypes.c_size_t()
            sent = send_message_timeout(
                foreground_hwnd,
                WM_APPCOMMAND,
                foreground_hwnd,
                lparam,
                SMTO_ABORTIFHUNG,
                SEND_TIMEOUT_MS,
                ctypes.byref(result),
            )
            logger.info(
                "Windows media command sent: action_id=%s appcommand=%d target=%s send=%d/%d success=%s",
                command,
                APPCOMMANDS[command],
                foreground_hwnd,
                index + 1,
                repeat,
                bool(sent),
            )
            if not sent:
                return MediaCommandResult(False, command, repeat, "No pude controlar la reproduccion.", "send_message_timeout_failed")
        return MediaCommandResult(True, command, repeat, "Listo.")
    except (AttributeError, OSError, ctypes.ArgumentError) as error:
        return MediaCommandResult(False, command, repeat, "No pude controlar la reproduccion.", type(error).__name__)
