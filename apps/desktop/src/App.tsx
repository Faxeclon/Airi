import { Bot, Brain, Code2, ListTodo, MessageSquare, ScrollText } from "lucide-react";
import { useState } from "react";
import type { FormEvent } from "react";
import type { Area, AvatarState, Project } from "@airi/shared-types";

const areas: Area[] = [
  { id: "area-life", name: "Vida", color: "#4f8cff", createdAt: new Date().toISOString() },
  { id: "area-work", name: "Trabajo", color: "#42b883", createdAt: new Date().toISOString() },
  { id: "area-learning", name: "Aprendizaje", color: "#f4a261", createdAt: new Date().toISOString() },
];

const projects: Project[] = [
  { id: "project-airi", areaId: "area-work", name: "Airi", status: "active", createdAt: new Date().toISOString() },
  { id: "project-personal-os", areaId: "area-life", name: "Sistema personal", status: "active", createdAt: new Date().toISOString() },
];

const avatarState: AvatarState = "idle";

const tabs = [
  { id: "tasks", label: "Tareas", icon: ListTodo },
  { id: "memory", label: "Memoria", icon: Brain },
  { id: "code", label: "Código", icon: Code2 },
  { id: "logs", label: "Logs", icon: ScrollText },
];

export function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      author: "Airi",
      content:
        "Base lista para conversar con runtime mock. Próximo paso: conectar intención, memoria relevante y proveedores reales.",
    },
    {
      role: "user",
      author: "Tú",
      content: "Construyamos la arquitectura sin quemar tokens ni tocar archivos reales todavía.",
    },
  ]);
  const [draft, setDraft] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content) return;

    setMessages((current) => [
      ...current,
      { role: "user", author: "Tú", content },
      {
        role: "assistant",
        author: "Airi",
        content: "Mock recibido. En la siguiente fase esto pasará por clasificación de intención y memoria relevante.",
      },
    ]);
    setDraft("");
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Bot aria-hidden="true" />
          <span>Airi</span>
        </div>
        <nav className="area-list" aria-label="Áreas">
          {areas.map((area) => (
            <button className="area-button" key={area.id} type="button">
              <span className="area-dot" style={{ background: area.color }} />
              {area.name}
            </button>
          ))}
        </nav>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <label>
            Proyecto
            <select defaultValue={projects[0].id}>
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
          </label>
          <span className="status-pill">API mock</span>
        </header>

        <section className="main-grid">
          <section className="chat-panel" aria-label="Chat">
            <div className="panel-title">
              <MessageSquare aria-hidden="true" />
              <h1>Conversación</h1>
            </div>
            <div className="message-list">
              {messages.map((message, index) => (
                <article className={`message ${message.role}`} key={`${message.role}-${index}`}>
                  <strong>{message.author}</strong>
                  <p>{message.content}</p>
                </article>
              ))}
            </div>
            <form className="composer" onSubmit={handleSubmit}>
              <input
                aria-label="Mensaje"
                onChange={(event) => setDraft(event.target.value)}
                placeholder="Escribe una instrucción para Airi..."
                value={draft}
              />
              <button type="submit">Enviar</button>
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
            <p>Panel preparado para tareas, memoria, código y logs. La lógica real queda como TODO de fases siguientes.</p>
          </div>
        </section>
      </section>
    </main>
  );
}
