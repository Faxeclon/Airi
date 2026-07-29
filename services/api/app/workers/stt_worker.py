"""Persistent faster-whisper worker.

Nothing in the FastAPI process imports faster-whisper or ctranslate2. A native
access violation therefore terminates this child instead of the API process.
"""

from __future__ import annotations

import faulthandler
import logging
import tempfile
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _collect_segments(segments: Any, max_audio_seconds: float) -> str:
    pieces: list[str] = []
    for segment in segments:
        start = getattr(segment, "start", 0.0) or 0.0
        end = getattr(segment, "end", start) or start
        if end > max_audio_seconds:
            break
        content = getattr(segment, "text", "").strip()
        if content:
            pieces.append(content)
    return " ".join(pieces).strip()


def _transcribe(model: Any, request: dict[str, Any], max_audio_seconds: float, default_language: str) -> dict[str, Any]:
    audio = request["audio"]
    suffix = request.get("suffix") or ".audio"
    language = (request.get("language") or default_language).strip() or None
    temporary_path: Path | None = None
    started_at = time.perf_counter()
    try:
        with tempfile.NamedTemporaryFile(prefix="airi-stt-worker-", suffix=suffix, delete=False) as temporary:
            temporary.write(audio)
            temporary_path = Path(temporary.name)
        logger.info("STT worker temp_created bytes=%d temp_path=%s extension=%s", len(audio), temporary_path, suffix)
        segments, info = model.transcribe(
            str(temporary_path),
            language=language,
            beam_size=5,
            condition_on_previous_text=False,
            vad_filter=False,
            temperature=0,
            initial_prompt=(
                "Comandos de una asistente personal en espanol: abre Discord, abre Spotify, "
                "abre WhatsApp, abre Steam, abre YouTube, abre YouTube Music, abre Chrome, "
                "abre Visual Studio Code, abre VS Code, abre el proyecto Airi, cierra Discord, "
                "cierra Spotify, cierra WhatsApp, cierra Steam, cierra Chrome, no abras Discord, "
                "no cierres Spotify."
            ),
        )
        text = _collect_segments(segments, max_audio_seconds)
        detected_language = getattr(info, "language", None) or language or default_language
        if not text:
            return {
                "ok": False,
                "status": "failed",
                "error_code": "no_speech",
                "user_message": "No se detecto voz en el audio.",
                "technical_message": "Whisper returned no segments",
                "duration_ms": round((time.perf_counter() - started_at) * 1000),
            }
        return {
            "ok": True,
            "status": "success",
            "text": text,
            "language": detected_language,
            "duration_ms": round((time.perf_counter() - started_at) * 1000),
        }
    except Exception as error:
        return {
            "ok": False,
            "status": "failed",
            "error_code": "transcription_failed",
            "user_message": "No pude procesar el audio grabado. El formato fue aceptado, pero no pudo transcribirse.",
            "technical_message": f"{type(error).__name__}: {str(error)[:200]}",
            "duration_ms": round((time.perf_counter() - started_at) * 1000),
        }
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def stt_worker_main(connection: Any, config: dict[str, Any]) -> None:
    """Load the native model once and serve serialized requests over a pipe."""
    faulthandler.enable()
    try:
        from faster_whisper import WhisperModel

        device = config["device"]
        compute_type = config["compute_type"]
        if compute_type == "auto":
            compute_type = "default"
        model = WhisperModel(config["model"], device=device, compute_type=compute_type)
        logger.info("STT worker model_loaded model=%s device=%s compute_type=%s", config["model"], device, compute_type)
        connection.send({"kind": "ready", "device": device, "compute_type": compute_type})
    except Exception as error:
        try:
            connection.send({
                "kind": "error",
                "status": "unavailable",
                "error_code": "worker_model_load_failed",
                "user_message": "No se pudo iniciar el motor STT local.",
                "technical_message": f"{type(error).__name__}: {str(error)[:200]}",
            })
        finally:
            connection.close()
        return

    try:
        while True:
            request = connection.recv()
            if request.get("kind") == "shutdown":
                return
            if request.get("kind") != "transcribe":
                continue
            result = _transcribe(model, request, config["max_audio_seconds"], config["language"])
            connection.send({"kind": "result", **result})
    except (EOFError, BrokenPipeError, OSError):
        return
    finally:
        connection.close()
