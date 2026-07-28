import logging
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel
from starlette.datastructures import UploadFile

from services.api.app.adapters.stt import FasterWhisperSTTAdapter, STTConfig, STTError
from services.api.app.actions.voice_command_normalizer import normalize_voice_command

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/stt", tags=["stt"])


class STTTranscriptionResponse(BaseModel):
    text: str
    suggested_text: str | None = None
    provider: str
    language: str
    correction_applied: bool = False
    correction_confidence: float = 0.0
    correction_reason: str | None = None


_ALLOWED_CONTENT_TYPES = {
    "audio/webm",
    "video/webm",
    "audio/ogg",
    "application/ogg",
    "audio/opus",
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/x-m4a",
}
_ALLOWED_EXTENSIONS = {".webm", ".ogg", ".opus", ".wav", ".mp3", ".m4a", ".mp4"}


def _normalized_content_type(upload: UploadFile) -> str:
    return (upload.content_type or "").split(";", 1)[0].lower().strip()


def _safe_extension(upload: UploadFile) -> str:
    filename = (upload.filename or "").lower()
    extension = "." + filename.rsplit(".", 1)[-1] if "." in filename else ""
    return extension if extension in _ALLOWED_EXTENSIONS else ""


def _audio_suffix(upload: UploadFile, content_type: str) -> str:
    extension = _safe_extension(upload)
    if extension:
        return extension
    return {
        "audio/webm": ".webm",
        "video/webm": ".webm",
        "audio/ogg": ".ogg",
        "application/ogg": ".ogg",
        "audio/opus": ".opus",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/mpeg": ".mp3",
        "audio/mp3": ".mp3",
        "audio/mp4": ".mp4",
        "audio/x-m4a": ".m4a",
    }.get(content_type, ".audio")


def _is_supported_audio(upload: UploadFile, content_type: str) -> bool:
    if content_type in _ALLOWED_CONTENT_TYPES:
        return True
    return content_type == "application/octet-stream" and bool(_safe_extension(upload))


@router.post("/transcribe", response_model=STTTranscriptionResponse)
async def transcribe_stt(request: Request) -> STTTranscriptionResponse:
    config = STTConfig.from_env()
    if config.provider != "faster_whisper":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="STT no esta configurado con faster-whisper.")

    content_type = request.headers.get("content-type", "").lower()
    if "multipart/form-data" not in content_type:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="STT requiere multipart/form-data.")
    try:
        form = await request.form()
    except RuntimeError as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="STT requiere instalar python-multipart.") from error

    upload = form.get("file")
    if not isinstance(upload, UploadFile):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Falta el campo file de audio.")
    normalized_type = _normalized_content_type(upload)
    if not _is_supported_audio(upload, normalized_type):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Tipo de audio no soportado: {normalized_type or 'desconocido'}. Formatos permitidos: webm, wav, mp3, ogg, mp4.",
        )

    audio = await upload.read(config.max_upload_bytes + 1)
    safe_filename = Path(upload.filename or "").name or "(sin nombre)"
    logger.info("STT request received content_type=%s normalized_type=%s filename=%s size_bytes=%d provider=%s model=%s", upload.content_type or "(vacio)", normalized_type or "(desconocido)", safe_filename, len(audio), config.provider, config.model)
    if not audio:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="El audio esta vacio.")
    if len(audio) < 512:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="No detecte audio suficiente. Intenta hablar un poco mas cerca del microfono.")
    if len(audio) > config.max_upload_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="El audio supera el limite permitido.")

    language_value = form.get("language")
    language = language_value.strip() if isinstance(language_value, str) else None
    adapter = FasterWhisperSTTAdapter(config)
    started_at = time.perf_counter()
    try:
        text, detected_language = adapter.transcribe_bytes(audio, _audio_suffix(upload, normalized_type), language)
    except STTError as error:
        logger.error("STT request failed provider=%s model=%s duration_ms=%d error_type=%s error=%s", config.provider, config.model, round((time.perf_counter() - started_at) * 1000), type(error).__name__, str(error)[:200])
        detail = str(error)
        if "transcribir" in detail.lower() or "procesar" in detail.lower():
            detail = "No pude procesar el audio grabado. El formato fue aceptado, pero no pudo transcribirse."
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=detail) from error
    finally:
        await upload.close()

    correction = normalize_voice_command(text)
    logger.info("STT request completed provider=%s model=%s duration_ms=%d output_chars=%d correction_applied=%s correction_confidence=%.2f", config.provider, config.model, round((time.perf_counter() - started_at) * 1000), len(text), correction.correction_applied, correction.correction_confidence)
    return STTTranscriptionResponse(
        text=text,
        suggested_text=correction.suggested_text,
        provider="faster_whisper",
        language=detected_language,
        correction_applied=correction.correction_applied,
        correction_confidence=correction.correction_confidence,
        correction_reason=correction.correction_reason,
    )

