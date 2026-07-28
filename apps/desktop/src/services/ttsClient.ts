const API_BASE_URL = import.meta.env.VITE_AIRI_API_BASE_URL ?? "http://127.0.0.1:8787";
const DEFAULT_TTS_VOLUME = 0.75;

let currentAudio: HTMLAudioElement | null = null;
let currentObjectUrl: string | null = null;
let cancelCurrentPlayback: (() => void) | null = null;

function cleanupCurrentAudio() {
  const cancelPlayback = cancelCurrentPlayback;
  cancelCurrentPlayback = null;
  cancelPlayback?.();

  if (currentAudio) {
    currentAudio.pause();
    currentAudio.src = "";
    currentAudio = null;
  }

  if (currentObjectUrl) {
    URL.revokeObjectURL(currentObjectUrl);
    currentObjectUrl = null;
  }
}

export type TTSConfig = {
  provider: string;
  autoplay: boolean;
};

export async function getTtsConfig(): Promise<TTSConfig> {
  const response = await fetch(`${API_BASE_URL}/tts/config`);
  if (!response.ok) {
    throw new Error(`TTS config error ${response.status}`);
  }

  return response.json() as Promise<TTSConfig>;
}

export function stopSpeech() {
  cleanupCurrentAudio();
}

export async function speakText(text: string): Promise<void> {
  const trimmed = text.trim();
  if (!trimmed) return;

  cleanupCurrentAudio();

  const response = await fetch(`${API_BASE_URL}/tts`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: trimmed }),
  });

  if (!response.ok) {
    throw new Error(`TTS error ${response.status}`);
  }

  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const audio = new Audio(objectUrl);
  audio.volume = DEFAULT_TTS_VOLUME;
  currentAudio = audio;
  currentObjectUrl = objectUrl;

  await new Promise<void>((resolve, reject) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      resolve();
    };
    const fail = (error: unknown) => {
      if (settled) return;
      settled = true;
      reject(error);
    };

    cancelCurrentPlayback = finish;
    audio.onended = finish;
    audio.onerror = () => fail(new Error("No pude reproducir el audio TTS."));
    void audio.play().catch(fail);
  }).finally(() => {
    if (currentAudio === audio) {
      cleanupCurrentAudio();
    }
  });
}