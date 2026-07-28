import logging
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

logger = logging.getLogger(__name__)
_MODEL_CACHE: dict[tuple[str, str, str], object] = {}


class STTError(RuntimeError):
    pass


@dataclass(frozen=True)
class STTConfig:
    provider: str
    model: str
    language: str
    device: str
    compute_type: str
    max_audio_seconds: float
    max_upload_bytes: int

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

        return cls(
            provider=os.getenv("AIRI_STT_PROVIDER", "faster_whisper").strip().lower(),
            model=os.getenv("AIRI_STT_MODEL", "small").strip() or "small",
            language=os.getenv("AIRI_STT_LANGUAGE", "es").strip() or "es",
            device=os.getenv("AIRI_STT_DEVICE", "auto").strip() or "auto",
            compute_type=os.getenv("AIRI_STT_COMPUTE_TYPE", "auto").strip() or "auto",
            max_audio_seconds=float_env("AIRI_STT_MAX_AUDIO_SECONDS", 30.0),
            max_upload_bytes=int_env("AIRI_STT_MAX_UPLOAD_MB", 20) * 1024 * 1024,
        )


class FasterWhisperSTTAdapter:
    def __init__(self, config: STTConfig | None = None) -> None:
        self.config = config or STTConfig.from_env()
        self._model = None

    @property
    def is_configured(self) -> bool:
        return self.config.provider == "faster_whisper"

    def _load_model(self):
        if self._model is not None:
            return self._model
        cache_key = (self.config.model, self.config.device, self.config.compute_type)
        cached_model = _MODEL_CACHE.get(cache_key)
        if cached_model is not None:
            self._model = cached_model
            return cached_model
        try:
            from faster_whisper import WhisperModel
        except ImportError as error:
            raise STTError("STT local requiere instalar faster-whisper.") from error

        device = self.config.device
        compute_type = self.config.compute_type
        if compute_type == "auto":
            compute_type = "default"
        try:
            self._model = WhisperModel(self.config.model, device=device, compute_type=compute_type)
            _MODEL_CACHE[cache_key] = self._model
            logger.info("STT model loaded provider=faster_whisper model=%s device=%s compute_type=%s", self.config.model, device, compute_type)
        except Exception as error:
            logger.error("STT model load failed error_type=%s error=%s", type(error).__name__, str(error)[:200])
            raise STTError("No se pudo cargar el modelo STT local.") from error
        return self._model

    def transcribe_bytes(self, audio: bytes, suffix: str, language: str | None = None) -> tuple[str, str]:
        if not audio:
            raise STTError("El audio esta vacio.")
        if len(audio) < 512:
            raise STTError("No detecte audio suficiente. Intenta hablar un poco mas cerca del microfono.")
        if len(audio) > self.config.max_upload_bytes:
            raise STTError("El audio supera el limite permitido.")

        model = self._load_model()
        temporary_path: Path | None = None
        started_at = time.perf_counter()
        try:
            with tempfile.NamedTemporaryFile(prefix="airi-stt-", suffix=suffix, delete=False) as temporary:
                temporary.write(audio)
                temporary_path = Path(temporary.name)
            logger.info("STT audio temp_created provider=faster_whisper model=%s content_bytes=%d temp_path=%s extension=%s", self.config.model, len(audio), temporary_path, suffix)
            requested_language = (language or self.config.language).strip() or None
            segments, info = model.transcribe(
                str(temporary_path),
                language=requested_language,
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
            text = self._collect_segments(segments)
            detected_language = getattr(info, "language", None) or requested_language or self.config.language
            if not text:
                raise STTError("No se detecto voz en el audio.")
            logger.info("STT transcription finished provider=faster_whisper model=%s duration_ms=%d language=%s", self.config.model, round((time.perf_counter() - started_at) * 1000), detected_language)
            return text, detected_language
        except STTError:
            raise
        except Exception as error:
            logger.error("STT transcription failed provider=faster_whisper model=%s duration_ms=%d error_type=%s error=%s", self.config.model, round((time.perf_counter() - started_at) * 1000), type(error).__name__, str(error)[:200])
            raise STTError("No se pudo transcribir el audio.") from error
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def _collect_segments(self, segments: Iterable[object]) -> str:
        pieces: list[str] = []
        for segment in segments:
            start = getattr(segment, "start", 0.0) or 0.0
            end = getattr(segment, "end", start) or start
            if end > self.config.max_audio_seconds:
                break
            content = getattr(segment, "text", "").strip()
            if content:
                pieces.append(content)
        return " ".join(pieces).strip()
