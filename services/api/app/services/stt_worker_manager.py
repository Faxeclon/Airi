"""Lifecycle manager for the isolated faster-whisper process."""

from __future__ import annotations

import asyncio
import logging
import multiprocessing
import time
from dataclasses import dataclass
from typing import Any

from services.api.app.adapters.stt import STTConfig
from services.api.app.workers.stt_worker import stt_worker_main

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SttExecutionResult:
    status: str
    text: str = ""
    language: str | None = None
    duration_ms: int = 0
    device: str | None = None
    compute_type: str | None = None
    worker_generation: int = 0
    error_code: str | None = None
    user_message: str | None = None
    technical_message: str | None = None


class STTWorkerManager:
    def __init__(self, config: STTConfig | None = None) -> None:
        self.config = config or STTConfig.from_env()
        self._process: multiprocessing.Process | None = None
        self._connection: Any = None
        self._lock = asyncio.Lock()
        self._generation = 0
        self._state = "stopped"

    @property
    def state(self) -> str:
        return self._state

    async def transcribe(self, audio: bytes, suffix: str, language: str | None = None) -> SttExecutionResult:
        async with self._lock:
            return await asyncio.get_running_loop().run_in_executor(
                None,
                self._transcribe_sync,
                audio,
                suffix,
                language,
            )

    def _transcribe_sync(self, audio: bytes, suffix: str, language: str | None) -> SttExecutionResult:
        started_at = time.perf_counter()
        ready = self._ensure_worker()
        if ready is not None:
            return ready
        try:
            self._connection.send({"kind": "transcribe", "audio": audio, "suffix": suffix, "language": language})
            if not self._connection.poll(self.config.worker_timeout_seconds):
                if self._process is None or not self._process.is_alive():
                    self._mark_dead("worker_crashed")
                    return self._failure(
                        "worker_crashed",
                        "stt_native_worker_crashed",
                        "El motor de voz se cerro inesperadamente. Puedes volver a intentarlo.",
                        "Worker exited before sending a response",
                        started_at,
                    )
                self._mark_dead("worker_timeout")
                return self._failure(
                    "timeout",
                    "stt_worker_timeout",
                    "La transcripcion tardo demasiado. Intenta grabar una frase mas corta o cambia a un modelo STT mas pequeno.",
                    "Worker response timeout",
                    started_at,
                )
            message = self._connection.recv()
        except (EOFError, BrokenPipeError, OSError) as error:
            technical = f"{type(error).__name__}: {str(error)[:200]}"
            self._mark_dead("worker_crashed")
            return self._failure(
                "worker_crashed",
                "stt_native_worker_crashed",
                "El motor de voz se cerro inesperadamente. Puedes volver a intentarlo.",
                technical,
                started_at,
            )
        if message.get("kind") != "result":
            return self._failure(
                "failed",
                message.get("error_code", "stt_worker_invalid_response"),
                message.get("user_message", "No pude procesar el audio grabado."),
                message.get("technical_message"),
                started_at,
            )
        return SttExecutionResult(
            status=message.get("status", "failed"),
            text=message.get("text", ""),
            language=message.get("language"),
            duration_ms=message.get("duration_ms", round((time.perf_counter() - started_at) * 1000)),
            device=self.config.device,
            compute_type="default" if self.config.compute_type == "auto" else self.config.compute_type,
            worker_generation=self._generation,
            error_code=message.get("error_code"),
            user_message=message.get("user_message"),
            technical_message=message.get("technical_message"),
        )

    def _ensure_worker(self) -> SttExecutionResult | None:
        if self._process is not None and self._process.is_alive() and self._connection is not None:
            return None
        self._cleanup()
        self._state = "starting"
        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe()
        config = {
            "model": self.config.model,
            "language": self.config.language,
            "device": self.config.device,
            "compute_type": self.config.compute_type,
            "max_audio_seconds": self.config.max_audio_seconds,
        }
        process = context.Process(target=stt_worker_main, args=(child, config), name="airi-stt-worker", daemon=True)
        process.start()
        child.close()
        self._process = process
        self._connection = parent
        self._generation += 1
        try:
            if not parent.poll(self.config.worker_timeout_seconds):
                if not process.is_alive():
                    self._mark_dead("worker_crashed")
                    return self._failure("worker_crashed", "stt_native_worker_crashed", "El motor de voz se cerro inesperadamente. Puedes volver a intentarlo.", "Worker exited while loading the model", time.perf_counter())
                self._mark_dead("worker_start_timeout")
                return self._failure("timeout", "stt_worker_start_timeout", "El motor de voz no pudo iniciar a tiempo.", "Worker startup timeout", time.perf_counter())
            message = parent.recv()
        except (EOFError, BrokenPipeError, OSError) as error:
            self._mark_dead("worker_crashed")
            return self._failure("worker_crashed", "stt_native_worker_crashed", "El motor de voz se cerro inesperadamente. Puedes volver a intentarlo.", f"{type(error).__name__}: {str(error)[:200]}", time.perf_counter())
        if message.get("kind") != "ready":
            self._state = "unavailable"
            technical = message.get("technical_message")
            self._cleanup()
            return self._failure("unavailable", message.get("error_code", "stt_worker_unavailable"), message.get("user_message", "El motor de voz local no esta disponible."), technical, time.perf_counter())
        self._state = "ready"
        logger.info("STT worker ready generation=%d model=%s device=%s compute_type=%s", self._generation, self.config.model, self.config.device, message.get("compute_type"))
        return None

    def _failure(self, status: str, code: str, user_message: str, technical: str | None, started_at: float) -> SttExecutionResult:
        return SttExecutionResult(status=status, duration_ms=round((time.perf_counter() - started_at) * 1000), device=self.config.device, compute_type=self.config.compute_type, worker_generation=self._generation, error_code=code, user_message=user_message, technical_message=technical)

    def _mark_dead(self, state: str) -> None:
        logger.error("STT worker state=%s generation=%d", state, self._generation)
        self._state = state
        self._cleanup()

    def _cleanup(self) -> None:
        if self._connection is not None:
            try:
                self._connection.close()
            except OSError:
                pass
        if self._process is not None:
            if self._process.is_alive():
                self._process.terminate()
                self._process.join(timeout=2)
        self._connection = None
        self._process = None

    def shutdown(self) -> None:
        if self._connection is not None:
            try:
                self._connection.send({"kind": "shutdown"})
            except (BrokenPipeError, OSError):
                pass
        self._cleanup()
        self._state = "stopped"


_manager: STTWorkerManager | None = None


def get_stt_worker_manager() -> STTWorkerManager:
    global _manager
    if _manager is None:
        _manager = STTWorkerManager()
    return _manager


def shutdown_stt_worker_manager() -> None:
    if _manager is not None:
        _manager.shutdown()
