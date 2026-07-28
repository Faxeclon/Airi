import os

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field

from services.api.app.adapters.elevenlabs_tts import ElevenLabsTTSAdapter, ElevenLabsTTSError


router = APIRouter(prefix="/tts", tags=["tts"])


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1200)


class TTSConfigResponse(BaseModel):
    provider: str
    autoplay: bool


def get_tts_provider() -> str:
    return os.getenv("AIRI_TTS_PROVIDER", "mock").strip().lower()


def get_tts_autoplay() -> bool:
    return os.getenv("AIRI_TTS_AUTOPLAY", "true").lower() != "false"


@router.get("/config", response_model=TTSConfigResponse)
def tts_config() -> TTSConfigResponse:
    return TTSConfigResponse(provider=get_tts_provider(), autoplay=get_tts_autoplay())


@router.post("")
async def synthesize_tts(request: TTSRequest) -> Response:
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="text no puede estar vacio.")

    if get_tts_provider() != "elevenlabs":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="TTS no esta configurado con ElevenLabs.",
        )

    adapter = ElevenLabsTTSAdapter()
    if not adapter.is_configured:
        missing = ", ".join(adapter.config.missing_fields)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ElevenLabs TTS no configurado. Faltan: {missing}.",
        )

    try:
        audio = await adapter.synthesize(text)
    except ElevenLabsTTSError as error:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    return Response(content=audio, media_type="audio/mpeg")
