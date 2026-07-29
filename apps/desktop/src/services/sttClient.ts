const API_BASE_URL = import.meta.env.VITE_AIRI_API_BASE_URL ?? "http://127.0.0.1:8787";

export const VOICE_AUTO_SEND = false;
export type STTTranscriptionResult = {
  text: string;
  suggested_text: string | null;
  provider: string;
  language: string;
  correction_applied: boolean;
  correction_confidence: number;
  correction_reason?: string | null;
  execution?: {
    status?: string;
    error_code?: string | null;
    user_message?: string | null;
    technical_message?: string | null;
    worker_generation?: number;
  };
};

export class STTClientError extends Error {
  readonly code?: string;
  readonly technicalMessage?: string;

  constructor(message: string, code?: string, technicalMessage?: string) {
    super(message);
    this.name = "STTClientError";
    this.code = code;
    this.technicalMessage = technicalMessage;
  }
}

export const PREFERRED_AUDIO_MIME_TYPES = [
  "audio/wav",
  "audio/webm;codecs=opus",
  "audio/webm",
  "audio/ogg;codecs=opus",
  "audio/mp4",
] as const;

export function audioFilenameForMimeType(mimeType: string): string {
  const normalized = mimeType.toLowerCase().split(";", 1)[0].trim();
  if (normalized.includes("webm")) return "speech.webm";
  if (normalized.includes("ogg") || normalized.includes("opus")) return "speech.ogg";
  if (normalized.includes("mp4")) return "speech.mp4";
  if (normalized.includes("wav")) return "speech.wav";
  if (normalized.includes("mpeg") || normalized.includes("mp3")) return "speech.mp3";
  return "speech.audio";
}

function downsampleTo16k(samples: Float32Array, sourceSampleRate: number): Float32Array {
  if (sourceSampleRate === 16000) return samples;
  const ratio = sourceSampleRate / 16000;
  const length = Math.max(1, Math.round(samples.length / ratio));
  const output = new Float32Array(length);
  for (let index = 0; index < length; index += 1) {
    const sourceIndex = Math.min(samples.length - 1, Math.floor(index * ratio));
    output[index] = samples[sourceIndex] ?? 0;
  }
  return output;
}

export function createWavBlob(chunks: Float32Array[], sourceSampleRate: number): Blob {
  const totalLength = chunks.reduce((total, chunk) => total + chunk.length, 0);
  const combined = new Float32Array(totalLength);
  let offset = 0;
  for (const chunk of chunks) {
    combined.set(chunk, offset);
    offset += chunk.length;
  }

  const samples = downsampleTo16k(combined, sourceSampleRate);
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeString = (position: number, value: string) => {
    for (let index = 0; index < value.length; index += 1) {
      view.setUint8(position + index, value.charCodeAt(index));
    }
  };

  writeString(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeString(8, "WAVE");
  writeString(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, 16000, true);
  view.setUint32(28, 16000 * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeString(36, "data");
  view.setUint32(40, samples.length * 2, true);

  for (let index = 0; index < samples.length; index += 1) {
    const sample = Math.max(-1, Math.min(1, samples[index] ?? 0));
    view.setInt16(44 + index * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
  }
  return new Blob([buffer], { type: "audio/wav" });
}

export async function transcribeAudio(
  audio: Blob,
  language = "es",
  filename = audioFilenameForMimeType(audio.type),
  durationSeconds?: number,
): Promise<STTTranscriptionResult> {
  if (!audio.size) throw new Error("El audio esta vacio.");

  const formData = new FormData();
  formData.append("file", audio, filename);
  formData.append("language", language);
  const startedAt = performance.now();
  if (import.meta.env.DEV) {
    console.debug("Airi STT recording", {
      mimeType: audio.type || "unknown",
      blobType: audio.type || "unknown",
      size: audio.size,
      durationSeconds: durationSeconds ?? null,
    });
  }

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), 90_000);
  try {
    const response = await fetch(`${API_BASE_URL}/stt/transcribe`, {
      method: "POST",
      body: formData,
      signal: controller.signal,
    });
    let payload: Partial<STTTranscriptionResult> & { detail?: string | Record<string, unknown> } = {};
    try {
      payload = (await response.json()) as Partial<STTTranscriptionResult> & { detail?: string };
    } catch {
      // Keep the HTTP error useful even when the server returns no JSON.
    }
    if (!response.ok) {
      const detail = payload.detail;
      if (detail && typeof detail === "object") {
        const userMessage = typeof detail.user_message === "string" ? detail.user_message : `STT error ${response.status}`;
        throw new STTClientError(userMessage, typeof detail.error_code === "string" ? detail.error_code : undefined, typeof detail.technical_message === "string" ? detail.technical_message : undefined);
      }
      throw new STTClientError(typeof detail === "string" ? detail : `STT error ${response.status}`);
    }
    const text = payload.text?.trim();
    if (!text) throw new Error("STT no devolvio texto.");
    return {
      text,
      suggested_text: payload.suggested_text?.trim() || null,
      provider: payload.provider || "faster_whisper",
      language: payload.language || language,
      correction_applied: payload.correction_applied === true,
      correction_confidence: payload.correction_confidence ?? 0,
      correction_reason: payload.correction_reason,
      execution: payload.execution,
    };
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("La transcripcion tardo demasiado. Intenta grabar una frase mas corta o cambia a un modelo STT mas pequeno.");
    }
    throw error;
  } finally {
    window.clearTimeout(timeoutId);
    if (import.meta.env.DEV) {
      console.debug("Airi STT request finished", { durationMs: Math.round(performance.now() - startedAt) });
    }
  }
}
