import { useEffect, useMemo, useRef, useState } from "react";
import type { FormEvent } from "react";
import { AiriOverlay } from "./components/AiriOverlay";
import { getTtsConfig, speakText, stopSpeech } from "./services/ttsClient";
import { createWavBlob, transcribeAudio } from "./services/sttClient";
import type { OverlayAvatarState } from "./types/avatar";
import type { ActionEvent, AiMode, AreaResponse, ChatEntry, ChatRuntimeResponse, MemoryResponse, ProjectResponse } from "./types/context";

const API_BASE_URL = import.meta.env.VITE_AIRI_API_BASE_URL ?? "http://127.0.0.1:8787";
const TTS_ENABLED_STORAGE_KEY = "airi_tts_enabled";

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
      audioProcessorRef.current?.disconnect();
      audioSourceRef.current?.disconnect();
      audioGainRef.current?.disconnect();
      void audioContextRef.current?.close();
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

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

  async function handleToggleRecording() {
    if (isRecording) {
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
      setIsRecording(false);
      setIsTranscribing(true);
      setAvatarState("thinking");

      try {
        const audio = createWavBlob(chunks, sampleRate);
        const result = await transcribeAudio(audio, "es", "speech.wav", durationSeconds);
        const transcript = result.suggested_text && result.correction_confidence >= 0.85 ? result.suggested_text : result.text;
        if (import.meta.env.DEV) {
          console.debug("Airi STT correction", {
            original: result.text,
            suggested: result.suggested_text,
            confidence: result.correction_confidence,
          });
        }
        setDraft((current) => {
          const existing = current.trim();
          return existing ? `${existing} ${transcript}` : transcript;
        });
        setError(null);
        setAvatarState("success");
      } catch (transcriptionError) {
        setError(transcriptionError instanceof Error ? transcriptionError.message : "No pude transcribir el audio.");
        setAvatarState("warning");
      } finally {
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
      setAvatarState("listening");
    } catch (recordingError) {
      mediaStreamRef.current?.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
      setError(recordingError instanceof DOMException && recordingError.name === "NotAllowedError" ? "Permiso de microfono denegado." : "No pude iniciar la grabacion.");
      setAvatarState("warning");
    }
  }

  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (sendingRef.current) return;

    const content = draft.trim();
    if (!content) return;

    sendingRef.current = true;
    setIsSending(true);
    setMessages((current) => [...current, { role: "user", author: "Tu", content }]);
    setDraft("");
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
    } catch {
      setError("No pude contactar el API conversacional.");
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: "No pude contactar el API conversacional." },
      ]);
      setAvatarState("error");
    } finally {
      sendingRef.current = false;
      setIsSending(false);
    }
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
      isSending={isSending}
      isRecording={isRecording}
      isTranscribing={isTranscribing}
      lastResponse={lastResponse}
      memories={memories}
      newAreaName={newAreaName}
      newGlobalMemoryContent={newGlobalMemoryContent}
      newMemoryContent={newMemoryContent}
      newProjectName={newProjectName}
      onAiModeChange={setAiMode}
      onAvatarStatePreview={setAvatarState}
      onAreaChange={setSelectedAreaId}
      onCreateArea={handleCreateArea}
      onCreateGlobalMemory={handleCreateGlobalMemory}
      onCreateMemory={handleCreateMemory}
      onCreateProject={handleCreateProject}
      onDeleteGlobalMemory={handleDeleteGlobalMemory}
      onDeleteMemory={handleDeleteMemory}
      onDraftChange={setDraft}
      onToggleRecording={handleToggleRecording}
      onNewAreaNameChange={setNewAreaName}
      onNewGlobalMemoryContentChange={setNewGlobalMemoryContent}
      onNewMemoryContentChange={setNewMemoryContent}
      onNewProjectNameChange={setNewProjectName}
      onProjectChange={setSelectedProjectId}
      onSendMessage={handleSendMessage}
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
