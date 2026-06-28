import { Bot, Brain, Code2, ListTodo, MessageSquare, Plus, ScrollText } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import type { AvatarState } from "@airi/shared-types";

const API_BASE_URL = import.meta.env.VITE_AIRI_API_BASE_URL ?? "http://127.0.0.1:8787";

type AreaResponse = {
  id: string;
  name: string;
  color?: string | null;
  created_at: string;
};

type ProjectResponse = {
  id: string;
  area_id: string;
  name: string;
  status: "active" | "paused" | "archived";
  created_at: string;
};

type ChatMockResponse = {
  provider: string;
  reply: string;
  intent: "task" | "coding" | "idea" | "organize" | "chat";
  area_id?: string | null;
  area_name?: string | null;
  project_id?: string | null;
  project_name?: string | null;
  conversation_id: string;
};

type ChatEntry = {
  role: "user" | "assistant";
  author: string;
  content: string;
};

const tabs = [
  { id: "tasks", label: "Tareas", icon: ListTodo },
  { id: "memory", label: "Memoria", icon: Brain },
  { id: "code", label: "Codigo", icon: Code2 },
  { id: "logs", label: "Logs", icon: ScrollText },
];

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
      content: "Lista para trabajar con areas, proyectos y chat mock.",
    },
  ]);
  const [draft, setDraft] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [avatarState, setAvatarState] = useState<AvatarState>("idle");
  const [error, setError] = useState<string | null>(null);

  const selectedArea = useMemo(
    () => areas.find((area) => area.id === selectedAreaId) ?? null,
    [areas, selectedAreaId],
  );
  const selectedProject = useMemo(
    () => projects.find((project) => project.id === selectedProjectId) ?? null,
    [projects, selectedProjectId],
  );

  useEffect(() => {
    apiRequest<AreaResponse[]>("/areas")
      .then((nextAreas) => {
        setAreas(nextAreas);
        setSelectedAreaId((current) => current ?? nextAreas[0]?.id ?? null);
        setAvatarState("success");
      })
      .catch(() => {
        setError("No se pudieron cargar las areas.");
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
      })
      .catch(() => {
        setError("No se pudieron cargar los proyectos.");
        setAvatarState("error");
      });
  }, [selectedAreaId]);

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
      setError("No se pudo crear el area.");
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
      setError("No se pudo crear el proyecto.");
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
      const response = await apiRequest<ChatMockResponse>("/chat/mock", {
        method: "POST",
        body: JSON.stringify({
          message: content,
          area_id: selectedAreaId,
          project_id: selectedProjectId,
          conversation_id: conversationId,
        }),
      });

      setConversationId(response.conversation_id);
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: response.reply },
      ]);
      setAvatarState("success");
    } catch {
      setError("No se pudo enviar el mensaje.");
      setMessages((current) => [
        ...current,
        { role: "assistant", author: "Airi", content: "No pude contactar el API mock." },
      ]);
      setAvatarState("error");
    }
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Bot aria-hidden="true" />
          <span>Airi</span>
        </div>

        <form className="inline-form dark" onSubmit={handleCreateArea}>
          <input
            aria-label="Nueva area"
            onChange={(event) => setNewAreaName(event.target.value)}
            placeholder="Nueva area"
            value={newAreaName}
          />
          <button aria-label="Crear area" type="submit" title="Crear area">
            <Plus aria-hidden="true" />
          </button>
        </form>

        <nav className="area-list" aria-label="Areas">
          {areas.map((area) => (
            <button
              className={`area-button ${area.id === selectedAreaId ? "active" : ""}`}
              key={area.id}
              onClick={() => setSelectedAreaId(area.id)}
              type="button"
            >
              <span className="area-dot" style={{ background: area.color ?? "#94a3b8" }} />
              {area.name}
            </button>
          ))}
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div className="context-stack">
            <span>Area: {selectedArea?.name ?? "Sin area"}</span>
            <span>Proyecto: {selectedProject?.name ?? "Sin proyecto"}</span>
          </div>
          <label>
            Proyecto
            <select
              onChange={(event) => setSelectedProjectId(event.target.value || null)}
              value={selectedProjectId ?? ""}
            >
              {projects.length === 0 ? <option value="">Sin proyectos</option> : null}
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
          </label>
          <span className={`status-pill status-${avatarState}`}>{avatarState}</span>
        </header>

        <section className="main-grid">
          <section className="chat-panel" aria-label="Chat">
            <div className="panel-title split-title">
              <span className="title-left">
                <MessageSquare aria-hidden="true" />
                <h1>Conversacion</h1>
              </span>
              <form className="inline-form" onSubmit={handleCreateProject}>
                <input
                  aria-label="Nuevo proyecto"
                  disabled={!selectedAreaId}
                  onChange={(event) => setNewProjectName(event.target.value)}
                  placeholder="Nuevo proyecto"
                  value={newProjectName}
                />
                <button disabled={!selectedAreaId} type="submit" title="Crear proyecto">
                  <Plus aria-hidden="true" />
                </button>
              </form>
            </div>

            {error ? <div className="error-banner">{error}</div> : null}

            <div className="message-list">
              {messages.map((message, index) => (
                <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
                  <strong>{message.author}</strong>
                  <p>{message.content}</p>
                </article>
              ))}
            </div>

            <form className="composer" onSubmit={handleSendMessage}>
              <input
                aria-label="Mensaje"
                onChange={(event) => setDraft(event.target.value)}
                placeholder="Escribe una instruccion para Airi..."
                value={draft}
              />
              <button disabled={avatarState === "thinking"} type="submit">
                Enviar
              </button>
            </form>
          </section>

          <aside className="avatar-panel" aria-label="Avatar 2D">
            <div className={`avatar-face avatar-${avatarState}`}>
              <span className="eye left" />
              <span className="eye right" />
              <span className="mouth" />
            </div>
            <strong>Avatar 2D</strong>
            <span>Estado: {avatarState}</span>
          </aside>
        </section>

        <section className="bottom-panel" aria-label="Panel inferior">
          <div className="tabs">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button className="tab" key={tab.id} type="button" title={tab.label}>
                  <Icon aria-hidden="true" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>
          <div className="tab-content">
            <p>Panel preparado para tareas, memoria, codigo y logs. Contexto activo conectado al chat mock.</p>
          </div>
        </section>
      </section>
    </main>
  );
}