import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { listen } from "@tauri-apps/api/event";
import { AiriOverlay } from "./components/AiriOverlay";
import { getTtsConfig, speakText, stopSpeech } from "./services/ttsClient";
import { createWavBlob, STTClientError, transcribeAudio } from "./services/sttClient";
import type { OverlayAvatarState } from "./types/avatar";
import type { ActionEvent, AiMode, AreaResponse, ChatEntry, ChatRuntimeResponse, HotkeyConfig, MemoryResponse, PendingVoiceCommand, ProjectResponse } from "./types/context";

const API_BASE_URL = import.meta.env.VITE_AIRI_API_BASE_URL ?? "http://127.0.0.1:8787";
const TTS_ENABLED_STORAGE_KEY = "airi_tts_enabled";
const GAMING_MODE_STORAGE_KEY = "airi_gaming_mode_enabled";
const PENDING_VOICE_COMMAND_STORAGE_KEY = "airi_pending_voice_command";
const GAMING_AUTO_PROCESS_VOICE_STORAGE_KEY = "airi_gaming_auto_process_voice";
const AIRI_GLOBAL_PTT_MAX_SECONDS = 12;
const AIRI_GLOBAL_PTT_DEBOUNCE_MS = 500;

type RecordingContext = {
  source: "manual_button" | "global_hotkey";
  startedWhileWindowVisible: boolean;
  startedWhileGamingMode: boolean;
};

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });

  if (!response.ok) {
    throw new Error(`API error ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

const TEMPORARY_AVATAR_STATE_DURATION_MS: Partial<Record<OverlayAvatarState, number>> = {
  success: 2400,
  error: 2600,
  warning: 2600,
};

export function App() {
  const [areas, setAreas] = useState<AreaResponse[]>([]);
  const [projects, setProjects] = useState<ProjectResponse[]>([]);
  const [memories, setMemories] = useState<MemoryResponse[]>([]);
  const [globalMemories, setGlobalMemories] = useState<MemoryResponse[]>([]);
  const [actionEvents, setActionEvents] = useState<ActionEvent[]>([]);
  const [selectedAreaId, setSelectedAreaId] = useState<string | null>(null);
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [newAreaName, setNewAreaName] = useState("");
  const [newProjectName, setNewProjectName] = useState("");
  const [newMemoryContent, setNewMemoryContent] = useState("");
  const [newGlobalMemoryContent, setNewGlobalMemoryContent] = useState("");
  const [messages, setMessages] = useState<ChatEntry[]>([
    {
      role: "assistant",
      author: "Airi",
      content: "Estoy lista. Dime que hacemos y uso el contexto actual.",
    },
  ]);
  const [draft, setDraft] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [avatarState, setAvatarState] = useState<OverlayAvatarState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [contextExpanded, setContextExpanded] = useState(false);
  const [aiMode, setAiMode] = useState<AiMode>("auto");
  const [gamingMode, setGamingMode] = useState(false);
  const [autoProcessBackgroundVoice] = useState(() => window.localStorage.getItem(GAMING_AUTO_PROCESS_VOICE_STORAGE_KEY) !== "false");
  const [hotkey, setHotkey] = useState<HotkeyConfig>("Scroll Lock");
  const [pendingVoiceCommand, setPendingVoiceCommand] = useState<PendingVoiceCommand | null>(() => {
    try {
      const stored = window.localStorage.getItem(PENDING_VOICE_COMMAND_STORAGE_KEY);
      return stored ? JSON.parse(stored) as PendingVoiceCommand : null;
    } catch {
      return null;
    }
  });
  const [isSending, setIsSending] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [ttsPreferenceLoaded, setTtsPreferenceLoaded] = useState(false);
  const sendingRef = useRef(false);
  const speechRunRef = useRef(0);
  const audioContextRef = useRef<AudioContext | null>(null);
  const audioSourceRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const audioProcessorRef = useRef<ScriptProcessorNode | null>(null);
  const audioGainRef = useRef<GainNode | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const recordedChunksRef = useRef<Float32Array[]>([]);
  const recordingSampleRateRef = useRef(48000);
  const recordingStartedAtRef = useRef(0);
  const toggleRecordingRef = useRef<() => void>(() => undefined);
  const recordingSourceRef = useRef<"manual_button" | "global_hotkey">("manual_button");
  const isWindowVisibleRef = useRef(true);
  const globalPttTimeoutRef = useRef<number | null>(null);
  const lastGlobalPttEventAtRef = useRef(0);
  const isRecordingRef = useRef(false);
  const gamingModeRef = useRef(false);
  const currentRecordingContextRef = useRef<RecordingContext | null>(null);

  const selectedArea = useMemo(
    () => areas.find((area) => area.id === selectedAreaId) ?? null,
    [areas, selectedAreaId],
  );
  const selectedProject = useMemo(
    () => projects.find((project) => project.id === selectedProjectId) ?? null,
    [projects, selectedProjectId],
  );
  const lastResponse = useMemo(
    () => [...messages].reverse().find((message) => message.role === "assistant") ?? null,
    [messages],
  );

  useEffect(() => {
    const storedPreference = window.localStorage.getItem(TTS_ENABLED_STORAGE_KEY);
    if (storedPreference != null) {
      setTtsEnabled(storedPreference === "true");
      setTtsPreferenceLoaded(true);
      return;
    }

    getTtsConfig()
      .then((config) => setTtsEnabled(config.autoplay))
      .catch(() => setTtsEnabled(true))
      .finally(() => setTtsPreferenceLoaded(true));
  }, []);

  useEffect(() => {
    setGamingMode(window.localStorage.getItem(GAMING_MODE_STORAGE_KEY) === "true");
    if (!("__TAURI_INTERNALS__" in window)) return;
    const unlistenHotkey = listen<string>("airi-hotkey-config", (event) => {
      console.log("Received airi-hotkey-config", event.payload);
      if (event.payload === "F13" || event.payload === "Scroll Lock" || event.payload === "Pause" || event.payload === "Unavailable") setHotkey(event.payload);
    });
    const unlistenPtt = listen<{ windowVisible?: boolean }>("airi-ptt-toggle", (event) => {
      const now = performance.now();
      if (now - lastGlobalPttEventAtRef.current < AIRI_GLOBAL_PTT_DEBOUNCE_MS) {
        console.info("[Airi PTT] Ignored duplicate hotkey event");
        return;
      }
      lastGlobalPttEventAtRef.current = now;
      console.info("[Airi PTT] Received airi-ptt-toggle");
      if (toggleRecordingRef.current) {
        console.info("[Airi PTT] Calling toggleRecordingRef.current()");
        if (!isRecordingRef.current) {
          const payload = event.payload;
          currentRecordingContextRef.current = {
            source: "global_hotkey",
            startedWhileWindowVisible: payload.windowVisible === true,
            startedWhileGamingMode: gamingModeRef.current,
          };
        }
        recordingSourceRef.current = "global_hotkey";
        void playPttBeep(isRecordingRef.current ? "stop" : "start");
        toggleRecordingRef.current();
      } else {
        console.warn("[Airi PTT] toggleRecordingRef.current is not ready");
      }
    });
    const unlistenVisibility = listen<{ visible: boolean }>("airi-window-visibility", (event) => {
      isWindowVisibleRef.current = event.payload.visible;
      console.info("[Airi PTT] Window visibility changed", event.payload);
    });
    void unlistenHotkey.catch((listenerError) => {
      console.error("[Airi PTT] Failed to register event listener", listenerError);
    });
    void unlistenPtt.catch((listenerError) => {
      console.error("[Airi PTT] Failed to register event listener", listenerError);
    });
    void unlistenVisibility.catch((listenerError) => {
      console.error("[Airi PTT] Failed to register event listener", listenerError);
    });
    return () => {
      void unlistenHotkey.then((stop) => stop(), () => undefined);
      void unlistenPtt.then((stop) => stop(), () => undefined);
      void unlistenVisibility.then((stop) => stop(), () => undefined);
    };
  }, []);

  function handleGamingModeChange(enabled: boolean) {
    setGamingMode(enabled);
    window.localStorage.setItem(GAMING_MODE_STORAGE_KEY, String(enabled));
  }

  gamingModeRef.current = gamingMode;

  useEffect(() => {
    if (pendingVoiceCommand) {
      window.localStorage.setItem(PENDING_VOICE_COMMAND_STORAGE_KEY, JSON.stringify(pendingVoiceCommand));
    } else {
      window.localStorage.removeItem(PENDING_VOICE_COMMAND_STORAGE_KEY);
    }
  }, [pendingVoiceCommand]);

  useEffect(() => {
    window.localStorage.setItem(GAMING_AUTO_PROCESS_VOICE_STORAGE_KEY, String(autoProcessBackgroundVoice));
  }, [autoProcessBackgroundVoice]);

  useEffect(() => {
    if (!ttsPreferenceLoaded) return;

    window.localStorage.setItem(TTS_ENABLED_STORAGE_KEY, String(ttsEnabled));
    if (!ttsEnabled) {
      speechRunRef.current += 1;
      stopSpeech();
      setAvatarState((current) => (current === "speaking" ? "idle" : current));
    }
  }, [ttsEnabled, ttsPreferenceLoaded]);

  function shouldSpeakAssistantReply(reply: string, providerUsed: string): boolean {
    const normalizedProvider = providerUsed.toLowerCase();
    const normalizedReply = reply.trim().toLowerCase();
    if (!ttsEnabled || !reply.trim()) return false;
    if (normalizedProvider.includes("mock") || normalizedProvider === "provider_error" || normalizedProvider === "future_provider") return false;
    if (normalizedReply.startsWith("no pude contactar")) return false;
    return true;
  }

  async function speakAssistantReply(reply: string) {
    const runId = speechRunRef.current + 1;
    speechRunRef.current = runId;
    setAvatarState("speaking");

    try {
      await speakText(reply);
    } catch (ttsError) {
      console.warn("Airi TTS playback failed", ttsError);
    } finally {
      if (speechRunRef.current === runId) {
        setAvatarState("idle");
      }
    }
  }

  function loadGlobalMemories() {
    apiRequest<MemoryResponse[]>("/memories")
      .then((nextMemories) => {
        setGlobalMemories(
          nextMemories
            .filter((memory) => memory.area_id == null && memory.project_id == null)
            .slice(0, 5),
        );
      })
      .catch(() => setError("No pude cargar memorias globales."));
  }

  function loadMemories(areaId: string | null, projectId: string | null) {
    const params = new URLSearchParams();
    if (areaId) params.set("area_id", areaId);
    if (projectId) params.set("project_id", projectId);
    const query = params.toString();
    apiRequest<MemoryResponse[]>(`/memories${query ? `?${query}` : ""}`)
      .then((nextMemories) => {
        setMemories(
          nextMemories
            .filter((memory) => memory.area_id != null || memory.project_id != null)
            .slice(0, 5),
        );
      })
      .catch(() => setError("No pude cargar memorias."));
  }

  useEffect(() => {
    loadGlobalMemories();
    apiRequest<AreaResponse[]>("/areas")
      .then((nextAreas) => {
        setAreas(nextAreas);
        setSelectedAreaId((current) => current ?? nextAreas[0]?.id ?? null);
        setError(null);
      })
      .catch(() => {
        setError("No pude cargar areas desde el API mock.");
        setAvatarState("error");
      });
  }, []);

  useEffect(() => {
    if (!selectedAreaId) {
      setProjects([]);
      setSelectedProjectId(null);
      setMemories([]);
      return;
    }

    apiRequest<ProjectResponse[]>(`/projects?area_id=${encodeURIComponent(selectedAreaId)}`)
      .then((nextProjects) => {
        setProjects(nextProjects);
        setSelectedProjectId((current) => {
          if (current && nextProjects.some((project) => project.id === current)) {
            return current;
          }
          return nextProjects[0]?.id ?? null;
        });
        setError(null);
      })
      .catch(() => {
        setError("No pude cargar proyectos desde el API mock.");
        setAvatarState("error");
      });
  }, [selectedAreaId]);

  useEffect(() => {
    loadMemories(selectedAreaId, selectedProjectId);
  }, [selectedAreaId, selectedProjectId]);

  useEffect(() => {
    const duration = TEMPORARY_AVATAR_STATE_DURATION_MS[avatarState];

    if (!duration) return;

    const timeoutId = window.setTimeout(() => {
      setAvatarState("idle");
    }, duration);

    return () => window.clearTimeout(timeoutId);
  }, [avatarState]);

  useEffect(() => {
    return () => {
      if (globalPttTimeoutRef.current != null) {
        window.clearTimeout(globalPttTimeoutRef.current);
      }
      audioProcessorRef.current?.disconnect();
      audioSourceRef.current?.disconnect();
      audioGainRef.current?.disconnect();
      void audioContextRef.current?.close();
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  isRecordingRef.current = isRecording;

  function playPttBeep(kind: "start" | "stop") {
    try {
      const context = new AudioContext();
      const oscillator = context.createOscillator();
      const gain = context.createGain();
      const duration = kind === "start" ? 0.07 : 0.09;
      oscillator.frequency.value = kind === "start" ? 880 : 620;
      oscillator.type = "sine";
      gain.gain.setValueAtTime(0.035, context.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, context.currentTime + duration);
      oscillator.connect(gain);
      gain.connect(context.destination);
      oscillator.start();
      oscillator.stop(context.currentTime + duration);
      oscillator.addEventListener("ended", () => void context.close(), { once: true });
    } catch (beepError) {
      console.debug("[Airi PTT] Local beep unavailable", beepError);
    }
  }

  function validateVoiceTranscription(text: string): { ok: boolean; reason?: string; sanitizedText?: string } {
    const sanitizedText = text.trim().replace(/\s+/g, " ");
    const normalized = sanitizedText.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
    if (normalized.length < 2) return { ok: false, reason: "too_short" };

    const blockedPhrases = [
      "suscribete",
      "gracias por ver",
      "subtitulos realizados",
      "subtitulos por la comunidad de amara",
      "amara org",
      "nos vemos en el proximo video",
      "thank you for watching",
      "comandos de una asistente personal",
      "asistente personal en espanol",
      "no abras discord",
      "no cierres spotify",
    ];
    const blockedPhrase = blockedPhrases.find((phrase) => normalized.includes(phrase));
    if (blockedPhrase) return { ok: false, reason: `blacklist:${blockedPhrase}` };

    const tokens = normalized.split(/[^\p{L}\p{N}]+/u).filter(Boolean);
    if (tokens.length < 4) return { ok: true, sanitizedText };

    const counts = new Map<string, number>();
    for (const token of tokens) counts.set(token, (counts.get(token) ?? 0) + 1);
    const highestCount = Math.max(...counts.values());
    const repeatedToken = highestCount >= 4 && highestCount / tokens.length >= 0.6;
    const repeatedPunctuation = (text.match(/,/g)?.length ?? 0) >= 4 && counts.size <= 2;
    if (repeatedToken) return { ok: false, reason: "repeated_token" };
    if (repeatedPunctuation) return { ok: false, reason: "repeated_punctuation" };
    return { ok: true, sanitizedText };
  }

  async function handleCreateArea(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = newAreaName.trim();
    if (!name) return;

    try {
      setAvatarState("thinking");
      const area = await apiRequest<AreaResponse>("/areas", {
        method: "POST",
        body: JSON.stringify({ name }),
      });
      setAreas((current) => [...current, area]);
      setSelectedAreaId(area.id);
      setNewAreaName("");
      setError(null);
      setAvatarState("success");
    } catch {
      setError("No pude crear el area.");
      setAvatarState("error");
    }
  }

  async function handleCreateProject(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = newProjectName.trim();
    if (!name || !selectedAreaId) return;

    try {
      setAvatarState("thinking");
      const project = await apiRequest<ProjectResponse>("/projects", {
        method: "POST",
        body: JSON.stringify({ area_id: selectedAreaId, name }),
      });
      setProjects((current) => [...current, project]);
      setSelectedProjectId(project.id);
      setNewProjectName("");
      setError(null);
      setAvatarState("success");
    } catch {
      setError("No pude crear el proyecto.");
      setAvatarState("error");
    }
  }

  async function handleCreateMemory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = newMemoryContent.trim();
    if (!content) return;

    try {
      setAvatarState("thinking");
      const memory = await apiRequest<MemoryResponse>("/memories", {
        method: "POST",
        body: JSON.stringify({
          content,
          area_id: selectedAreaId,
          project_id: selectedProjectId,
          type: "note",
          importance: "medium",
          tags: [],
        }),
      });
      setMemories((current) => [memory, ...current].slice(0, 5));
      setNewMemoryContent("");
      setError(null);
      setAvatarState("success");
    } catch {
      setError("No pude guardar esa memoria.");
      setAvatarState("error");
    }
  }

  async function handleDeleteMemory(memoryId: string) {
    try {
      await apiRequest<void>(`/memories/${memoryId}`, { method: "DELETE" });
      setMemories((current) => current.filter((memory) => memory.id !== memoryId));
    } catch {
      setError("No pude eliminar esa memoria.");
      setAvatarState("error");
    }
  }

  async function handleCreateGlobalMemory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = newGlobalMemoryContent.trim();
    if (!content) return;

    try {
      setAvatarState("thinking");
      const memory = await apiRequest<MemoryResponse>("/memories", {
        method: "POST",
        body: JSON.stringify({
          content,
          area_id: null,
          project_id: null,
          type: "preference",
          importance: "medium",
          tags: ["global"],
        }),
      });
      setGlobalMemories((current) => [memory, ...current].slice(0, 5));
      setNewGlobalMemoryContent("");
      setError(null);
      setAvatarState("success");
      loadGlobalMemories();
    } catch {
      setError("No pude guardar esa memoria global.");
      setAvatarState("error");
    }
  }

  async function handleDeleteGlobalMemory(memoryId: string) {
    try {
      await apiRequest<void>(`/memories/${memoryId}`, { method: "DELETE" });
      setGlobalMemories((current) => current.filter((memory) => memory.id !== memoryId));
      loadGlobalMemories();
    } catch {
      setError("No pude eliminar esa memoria global.");
      setAvatarState("error");
    }
  }

  function savePendingVoiceCommand(text: string, notice?: string) {
    const pending = {
      text,
      createdAt: new Date().toISOString(),
      source: "background_hotkey" as const,
    };
    const voiceEvent: ActionEvent = {
      id: `voice-${Date.now()}`,
      timestamp: pending.createdAt,
      type: "voice",
      label: "Voz",
      description: `Transcribí: ${text}`,
      status: "success",
      source: "local_action",
    };
    setPendingVoiceCommand(pending);
    setActionEvents((current) => [voiceEvent, ...current].slice(0, 10));
    console.info("[Airi PTT] Saved pending voice command");
    if (notice && ttsEnabled) void speakAssistantReply(notice);
  }

  function recordBackgroundVoiceActivity(text: string) {
    const event: ActionEvent = {
      id: `voice-${Date.now()}`,
      timestamp: new Date().toISOString(),
      type: "voice",
      label: "Voz",
      description: `Transcribí: ${text}`,
      status: "success",
      source: "local_action",
    };
    setActionEvents((current) => [event, ...current].slice(0, 10));
  }

  function recordSttFailureActivity(error: unknown) {
    const message = error instanceof Error ? error.message : "No pude transcribir el audio.";
    const code = error instanceof STTClientError ? error.code : undefined;
    const event: ActionEvent = {
      id: `voice-error-${Date.now()}`,
      timestamp: new Date().toISOString(),
      type: "error",
      label: "Voz",
      description: code ? `${message} (${code})` : message,
      status: "error",
      source: "local_action",
    };
    setActionEvents((current) => [event, ...current].slice(0, 10));
  }

  async function handleToggleRecording() {
    if (isRecording) {
      const recordingSource = recordingSourceRef.current;
      const recordingContext = currentRecordingContextRef.current ?? {
        source: recordingSource,
        startedWhileWindowVisible: true,
        startedWhileGamingMode: false,
      };
      const chunks = recordedChunksRef.current;
      const sampleRate = recordingSampleRateRef.current;
      const durationSeconds = Math.max(0, (performance.now() - recordingStartedAtRef.current) / 1000);
      audioProcessorRef.current?.disconnect();
      audioSourceRef.current?.disconnect();
      audioGainRef.current?.disconnect();
      void audioContextRef.current?.close();
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
      audioProcessorRef.current = null;
      audioSourceRef.current = null;
      audioGainRef.current = null;
      audioContextRef.current = null;
      mediaStreamRef.current = null;
      recordedChunksRef.current = [];
      if (globalPttTimeoutRef.current != null) {
        window.clearTimeout(globalPttTimeoutRef.current);
        globalPttTimeoutRef.current = null;
      }
      if (recordingSource === "global_hotkey") {
        console.info("[Airi PTT] Recording stopped by global hotkey");
        playPttBeep("stop");
      }
      setIsRecording(false);
      setIsTranscribing(true);
      setAvatarState("thinking");

      try {
        const audio = createWavBlob(chunks, sampleRate);
        const result = await transcribeAudio(audio, "es", "speech.wav", durationSeconds);
        const transcript = result.suggested_text && result.correction_confidence >= 0.85 ? result.suggested_text : result.text;
        console.info("[Airi PTT] Transcription result:", transcript);
        if (import.meta.env.DEV) {
          console.debug("Airi STT correction", {
            original: result.text,
            suggested: result.suggested_text,
            confidence: result.correction_confidence,
          });
        }
        const validation = validateVoiceTranscription(transcript);
        if (!validation.ok) {
          console.info("[Airi PTT] Rejected transcription:", validation.reason);
          setError("No entendí bien el comando. Intenta de nuevo.");
          setAvatarState("warning");
          return;
        }
        const safeTranscript = validation.sanitizedText ?? transcript.trim();
        const isBackgroundVoice = recordingContext.source === "global_hotkey" && !recordingContext.startedWhileWindowVisible;
        const shouldAutoProcess = isBackgroundVoice && recordingContext.startedWhileGamingMode && autoProcessBackgroundVoice;
        if (!isBackgroundVoice) setDraft((current) => {
          const existing = current.trim();
          return existing ? `${existing} ${safeTranscript}` : safeTranscript;
        });
        if (shouldAutoProcess) {
          setPendingVoiceCommand(null);
          const sent = await sendUserMessage(safeTranscript, "background_voice");
          if (!sent) {
            savePendingVoiceCommand(safeTranscript, "No pude procesarlo ahora. Dejé el comando pendiente.");
          } else {
            recordBackgroundVoiceActivity(safeTranscript);
          }
        } else if (isBackgroundVoice) {
          savePendingVoiceCommand(safeTranscript, "Te escuché. Dejé el comando pendiente.");
        }
        setError(null);
        setAvatarState("success");
      } catch (transcriptionError) {
        setError(transcriptionError instanceof Error ? transcriptionError.message : "No pude transcribir el audio.");
        recordSttFailureActivity(transcriptionError);
        setAvatarState("warning");
      } finally {
        currentRecordingContextRef.current = null;
        setIsTranscribing(false);
      }
      return;
    }

    if (!navigator.mediaDevices?.getUserMedia || typeof AudioContext === "undefined") {
      setError("Este entorno no soporta grabacion de voz.");
      setAvatarState("warning");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const context = new AudioContext();
      await context.resume();
      const source = context.createMediaStreamSource(stream);
      const processor = context.createScriptProcessor(4096, 1, 1);
      const gain = context.createGain();
      gain.gain.value = 0;
      recordedChunksRef.current = [];
      recordingSampleRateRef.current = context.sampleRate;
      recordingStartedAtRef.current = performance.now();
      mediaStreamRef.current = stream;
      audioContextRef.current = context;
      audioSourceRef.current = source;
      audioProcessorRef.current = processor;
      audioGainRef.current = gain;
      processor.onaudioprocess = (event) => {
        const input = event.inputBuffer.getChannelData(0);
        recordedChunksRef.current.push(new Float32Array(input));
      };
      source.connect(processor);
      processor.connect(gain);
      gain.connect(context.destination);
      setError(null);
      setIsRecording(true);
      if (recordingSourceRef.current === "global_hotkey") {
        console.info("[Airi PTT] Recording started by global hotkey");
        globalPttTimeoutRef.current = window.setTimeout(() => {
          globalPttTimeoutRef.current = null;
          console.info("[Airi PTT] Max recording duration reached, stopping automatically");
          toggleRecordingRef.current();
        }, AIRI_GLOBAL_PTT_MAX_SECONDS * 1000);
      }
      setAvatarState("listening");
    } catch (recordingError) {
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
      setError(recordingError instanceof DOMException && recordingError.name === "NotAllowedError" ? "Permiso de microfono denegado." : "No pude iniciar la grabacion.");
      setAvatarState("warning");
    }
  }

  toggleRecordingRef.current = handleToggleRecording;

  function handleButtonToggleRecording() {
    recordingSourceRef.current = "manual_button";
    if (!isRecordingRef.current) {
      currentRecordingContextRef.current = {
        source: "manual_button",
        startedWhileWindowVisible: true,
        startedWhileGamingMode: gamingModeRef.current,
      };
    }
    handleToggleRecording();
  }

  function handleUsePendingVoiceCommand() {
    if (!pendingVoiceCommand) return;
    setDraft((current) => {
      const existing = current.trim();
      return existing ? `${existing} ${pendingVoiceCommand.text}` : pendingVoiceCommand.text;
    });
    setPendingVoiceCommand(null);
    console.info("[Airi PTT] pendingVoiceCommand usado");
  }

  function handleDiscardPendingVoiceCommand() {
    setPendingVoiceCommand(null);
    console.info("[Airi PTT] pendingVoiceCommand descartado");
  }

  async function sendUserMessage(content: string, source: "typed" | "background_voice"): Promise<boolean> {
    if (sendingRef.current || !content.trim()) return false;

    sendingRef.current = true;
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", author: "Tu", content }]);
    if (source === "typed") setDraft("");
    setAvatarState("thinking");
    setError(null);

    try {
      const response = await apiRequest<ChatRuntimeResponse>("/chat", {
        method: "POST",
        body: JSON.stringify({
          message: content,
          area_id: selectedAreaId,
          project_id: selectedProjectId,
          conversation_id: conversationId,
          provider: aiMode,
          gaming_mode: gamingModeRef.current,
        }),
      });

      setConversationId(response.conversation_id);
      if (response.action_event) {
        setActionEvents((current) => [response.action_event as ActionEvent, ...current].slice(0, 10));
      }
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: response.reply },
      ]);

      if (response.memory_saved) {
        loadMemories(selectedAreaId, selectedProjectId);
      }

      setAvatarState(response.avatar_state);
      if (shouldSpeakAssistantReply(response.reply, response.provider_used)) {
        void speakAssistantReply(response.reply);
      }
      return true;
    } catch {
      setError("No pude contactar el API conversacional.");
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: "No pude contactar el API conversacional." },
      ]);
      setAvatarState("error");
      return false;
    } finally {
      sendingRef.current = false;
      setIsSending(false);
    }
  }

  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await sendUserMessage(draft.trim(), "typed");
  }

  return (
    <AiriOverlay
      aiMode={aiMode}
      areas={areas}
      avatarState={avatarState}
      contextExpanded={contextExpanded}
      draft={draft}
      error={error}
      globalMemories={globalMemories}
      actionEvents={actionEvents}
      gamingMode={gamingMode}
      hotkey={hotkey}
      isSending={isSending}
      isRecording={isRecording}
      isTranscribing={isTranscribing}
      lastResponse={lastResponse}
      pendingVoiceCommand={pendingVoiceCommand}
      memories={memories}
      newAreaName={newAreaName}
      newGlobalMemoryContent={newGlobalMemoryContent}
      newMemoryContent={newMemoryContent}
      newProjectName={newProjectName}
      onAiModeChange={setAiMode}
      onGamingModeChange={handleGamingModeChange}
      onAvatarStatePreview={setAvatarState}
      onPttDebug={() => {
        console.info("[Airi PTT] Calling toggleRecordingRef.current() from Dev");
        toggleRecordingRef.current();
      }}
      onAreaChange={setSelectedAreaId}
      onCreateArea={handleCreateArea}
      onCreateGlobalMemory={handleCreateGlobalMemory}
      onCreateMemory={handleCreateMemory}
      onCreateProject={handleCreateProject}
      onDeleteGlobalMemory={handleDeleteGlobalMemory}
      onDeleteMemory={handleDeleteMemory}
      onDraftChange={setDraft}
      onToggleRecording={handleButtonToggleRecording}
      onNewAreaNameChange={setNewAreaName}
      onNewGlobalMemoryContentChange={setNewGlobalMemoryContent}
      onNewMemoryContentChange={setNewMemoryContent}
      onNewProjectNameChange={setNewProjectName}
      onProjectChange={setSelectedProjectId}
      onSendMessage={handleSendMessage}
      onUsePendingVoiceCommand={handleUsePendingVoiceCommand}
      onDiscardPendingVoiceCommand={handleDiscardPendingVoiceCommand}
      onToggleContext={() => setContextExpanded((current) => !current)}
      onTtsEnabledChange={setTtsEnabled}
      projects={projects}
      selectedAreaId={selectedAreaId}
      selectedAreaName={selectedArea?.name ?? "Sin area"}
      selectedProjectId={selectedProjectId}
      selectedProjectName={selectedProject?.name ?? "Sin proyecto"}
      ttsEnabled={ttsEnabled}
    />
  );
}
