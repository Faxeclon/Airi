import math
import os
from dataclasses import dataclass

import httpx



def _env_float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
        return value if math.isfinite(value) and 0.0 <= value <= 1.0 else default
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class ElevenLabsTTSError(RuntimeError):
    pass


@dataclass(frozen=True)
class ElevenLabsTTSConfig:
    api_key: str | None
    voice_id: str | None
    model_id: str
    output_format: str
    stability: float
    similarity_boost: float
    style: float
    use_speaker_boost: bool

    @classmethod
    def from_env(cls) -> "ElevenLabsTTSConfig":
        return cls(
            api_key=os.getenv("ELEVENLABS_API_KEY"),
            voice_id=os.getenv("ELEVENLABS_VOICE_ID"),
            model_id=os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2"),
            output_format=os.getenv("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128"),
            stability=_env_float("ELEVENLABS_STABILITY", 0.65),
            similarity_boost=_env_float("ELEVENLABS_SIMILARITY_BOOST", 0.70),
            style=_env_float("ELEVENLABS_STYLE", 0.05),
            use_speaker_boost=_env_bool("ELEVENLABS_USE_SPEAKER_BOOST", False),
        )

    @property
    def missing_fields(self) -> list[str]:
        missing: list[str] = []
        if not self.api_key:
            missing.append("ELEVENLABS_API_KEY")
        if not self.voice_id:
            missing.append("ELEVENLABS_VOICE_ID")
        return missing


class ElevenLabsTTSAdapter:
    def __init__(self, config: ElevenLabsTTSConfig | None = None) -> None:
        self.config = config or ElevenLabsTTSConfig.from_env()

    @property
    def is_configured(self) -> bool:
        return not self.config.missing_fields

    async def synthesize(self, text: str) -> bytes:
        if self.config.missing_fields:
            missing = ", ".join(self.config.missing_fields)
            raise ElevenLabsTTSError(f"ElevenLabs TTS no configurado. Faltan: {missing}.")

        assert self.config.api_key is not None
        assert self.config.voice_id is not None

        url = (
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.config.voice_id}"
            f"?output_format={self.config.output_format}"
        )
        payload = {
            "text": text,
            "model_id": self.config.model_id,
            "voice_settings": {
                "stability": self.config.stability,
                "similarity_boost": self.config.similarity_boost,
                "style": self.config.style,
                "use_speaker_boost": self.config.use_speaker_boost,
            },
        }
        headers = {
            "xi-api-key": self.config.api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                return response.content
        except httpx.HTTPStatusError as error:
            status_code = error.response.status_code
            raise ElevenLabsTTSError(f"ElevenLabs TTS fallo con estado HTTP {status_code}.") from error
        except httpx.RequestError as error:
            raise ElevenLabsTTSError("ElevenLabs TTS no respondio.") from error
