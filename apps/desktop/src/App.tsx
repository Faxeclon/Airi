import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { AiriOverlay } from "./components/AiriOverlay";
import type { OverlayAvatarState } from "./types/avatar";
import type { AiMode, AreaResponse, ChatEntry, ChatRuntimeResponse, ProjectResponse } from "./types/context";

const API_BASE_URL = import.meta.env.VITE_AIRI_API_BASE_URL ?? "http://127.0.0.1:8787";

async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });

  if (!response.ok) {
    throw new Error(`API error ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function App() {
  const [areas, setAreas] = useState<AreaResponse[]>([]);
  const [projects, setProjects] = useState<ProjectResponse[]>([]);
  const [selectedAreaId, setSelectedAreaId] = useState<string | null>(null);
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null);
  const [newAreaName, setNewAreaName] = useState("");
  const [newProjectName, setNewProjectName] = useState("");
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
    if (avatarState !== "success") return;
    const timeoutId = window.setTimeout(() => setAvatarState("idle"), 2600);
    return () => window.clearTimeout(timeoutId);
  }, [avatarState]);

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

  async function handleSendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content) return;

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
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: response.reply },
      ]);
      setAvatarState(response.avatar_state);
    } catch {
      setError("No pude contactar el API conversacional.");
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: "No pude contactar el API conversacional." },
      ]);
      setAvatarState("error");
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
      lastResponse={lastResponse}
      newAreaName={newAreaName}
      newProjectName={newProjectName}
      onAiModeChange={setAiMode}
      onAreaChange={setSelectedAreaId}
      onCreateArea={handleCreateArea}
      onCreateProject={handleCreateProject}
      onDraftChange={setDraft}
      onNewAreaNameChange={setNewAreaName}
      onNewProjectNameChange={setNewProjectName}
      onProjectChange={setSelectedProjectId}
      onSendMessage={handleSendMessage}
      onToggleContext={() => setContextExpanded((current) => !current)}
      projects={projects}
      selectedAreaId={selectedAreaId}
      selectedAreaName={selectedArea?.name ?? "Sin area"}
      selectedProjectId={selectedProjectId}
      selectedProjectName={selectedProject?.name ?? "Sin proyecto"}
    />
  );
}