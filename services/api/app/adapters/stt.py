"""Configuration and safe validation for the isolated local STT worker.

This module is intentionally free of faster-whisper/ctranslate2 imports. The
native runtime is loaded only inside ``services.api.app.workers.stt_worker``.
"""

import os
from dataclasses import dataclass


class STTError(RuntimeError):
    """Controlled STT error suitable for returning to the API client."""


@dataclass(frozen=True)
class STTConfig:
    provider: str
    model: str
    language: str
    device: str
    compute_type: str
    max_audio_seconds: float
    max_upload_bytes: int
    worker_timeout_seconds: float
    process_isolation: bool
    preload: bool

    @classmethod
    def from_env(cls) -> "STTConfig":
        def float_env(name: str, default: float) -> float:
            try:
                value = float(os.getenv(name, str(default)))
                return value if value > 0 else default
            except ValueError:
                return default

        def int_env(name: str, default: int) -> int:
            try:
                value = int(os.getenv(name, str(default)))
                return value if value > 0 else default
            except ValueError:
                return default

        def bool_env(name: str, default: bool) -> bool:
            value = os.getenv(name)
            if value is None:
                return default
            return value.strip().lower() in {"1", "true", "yes", "on"}

        return cls(
            provider=os.getenv("AIRI_STT_PROVIDER", "faster_whisper").strip().lower(),
            model=os.getenv("AIRI_STT_MODEL", "small").strip() or "small",
            language=os.getenv("AIRI_STT_LANGUAGE", "es").strip() or "es",
            device=os.getenv("AIRI_STT_DEVICE", "auto").strip() or "auto",
            compute_type=os.getenv("AIRI_STT_COMPUTE_TYPE", "auto").strip() or "auto",
            max_audio_seconds=float_env("AIRI_STT_MAX_AUDIO_SECONDS", 30.0),
            max_upload_bytes=int_env("AIRI_STT_MAX_UPLOAD_MB", 20) * 1024 * 1024,
            worker_timeout_seconds=float_env("AIRI_STT_WORKER_TIMEOUT_SECONDS", 90.0),
            process_isolation=bool_env("AIRI_STT_PROCESS_ISOLATION", True),
            preload=bool_env("AIRI_STT_PRELOAD", False),
        )


class FasterWhisperSTTAdapter:
    """Compatibility facade for callers that only need STT configuration.

    Actual transcription is deliberately delegated to the persistent child
    process by the STT router. Keeping this facade avoids loading native code
    when importing the FastAPI application.
    """

    def __init__(self, config: STTConfig | None = None) -> None:
        self.config = config or STTConfig.from_env()

    @property
    def is_configured(self) -> bool:
        return self.config.provider == "faster_whisper"
