import { Brain, ChevronDown, Code2, ListTodo, Plus, ScrollText, Trash2 } from "lucide-react";
import type { FormEvent } from "react";
import { useState } from "react";
import { SUPPORTED_AVATAR_STATES } from "../avatar/avatarStates";
import { ActionHistory } from "./ActionHistory";
import type { OverlayAvatarState } from "../types/avatar";
import type { ActionEvent, AiMode, AreaResponse, HotkeyConfig, MemoryResponse, ProjectResponse } from "../types/context";

type ContextPanelProps = {
  expanded: boolean;
  areas: AreaResponse[];
  projects: ProjectResponse[];
  memories: MemoryResponse[];
  globalMemories: MemoryResponse[];
  actionEvents: ActionEvent[];
  gamingMode: boolean;
  hotkey: HotkeyConfig;
  selectedAreaId: string | null;
  selectedProjectId: string | null;
  selectedAreaName: string;
  selectedProjectName: string;
  aiMode: AiMode;
  ttsEnabled: boolean;
  newAreaName: string;
  newProjectName: string;
  newMemoryContent: string;
  newGlobalMemoryContent: string;
  onToggle: () => void;
  onAreaChange: (areaId: string | null) => void;
  onProjectChange: (projectId: string | null) => void;
  onAiModeChange: (mode: AiMode) => void;
  onGamingModeChange: (enabled: boolean) => void;
  onTtsEnabledChange: (enabled: boolean) => void;
  onAvatarStatePreview?: (state: OverlayAvatarState) => void;
  onPttDebug?: () => void;
  onNewAreaNameChange: (value: string) => void;
  onNewProjectNameChange: (value: string) => void;
  onNewMemoryContentChange: (value: string) => void;
  onNewGlobalMemoryContentChange: (value: string) => void;
  onCreateArea: (event: FormEvent<HTMLFormElement>) => void;
  onCreateProject: (event: FormEvent<HTMLFormElement>) => void;
  onCreateMemory: (event: FormEvent<HTMLFormElement>) => void;
  onCreateGlobalMemory: (event: FormEvent<HTMLFormElement>) => void;
  onDeleteMemory: (memoryId: string) => void;
  onDeleteGlobalMemory: (memoryId: string) => void;
};

const tabs = [
  { id: "memory", label: "Memoria", icon: Brain },
  { id: "code", label: "Codigo", icon: Code2 },
  { id: "logs", label: "Logs", icon: ScrollText },
  { id: "tasks", label: "Tareas", icon: ListTodo },
];

const drawerTabs = [
  { id: "context", label: "Contexto" },
  { id: "model", label: "Modelo / Voz" },
  { id: "memory", label: "Memoria" },
  { id: "activity", label: "Actividad" },
  { id: "dev", label: "Dev" },
] as const;
type DrawerTab = (typeof drawerTabs)[number]["id"];

export function ContextPanel({
  expanded,
  areas,
  projects,
  memories,
  globalMemories,
  actionEvents,
  gamingMode,
  hotkey,
  selectedAreaId,
  selectedProjectId,
  selectedAreaName,
  selectedProjectName,
  aiMode,
  ttsEnabled,
  newAreaName,
  newProjectName,
  newMemoryContent,
  newGlobalMemoryContent,
  onToggle,
  onAreaChange,
  onProjectChange,
  onAiModeChange,
  onGamingModeChange,
  onTtsEnabledChange,
  onAvatarStatePreview,
  onPttDebug,
  onNewAreaNameChange,
  onNewProjectNameChange,
  onNewMemoryContentChange,
  onNewGlobalMemoryContentChange,
  onCreateArea,
  onCreateProject,
  onCreateMemory,
  onCreateGlobalMemory,
  onDeleteMemory,
  onDeleteGlobalMemory,
}: ContextPanelProps) {
  const [activeTab, setActiveTab] = useState<DrawerTab>("context");

  return (
    <section className={`context-panel ${expanded ? "expanded" : ""}`} aria-label="Contexto de Airi">
      <button className="context-toggle" onClick={onToggle} type="button">
        <span>{selectedAreaName} / {selectedProjectName}</span>
        <ChevronDown aria-hidden="true" />
      </button>

      {expanded ? (
        <div className="context-drawer context-content">
          <nav className="context-tabs" aria-label="Secciones del contexto">
            {drawerTabs.filter((tab) => tab.id !== "dev" || import.meta.env.DEV).map((tab) => (
              <button
                className={activeTab === tab.id ? "active" : ""}
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                type="button"
              >
                {tab.label}
              </button>
            ))}
          </nav>

          <div className="context-tab-content">

          {activeTab === "context" ? <section className="context-section context-section-current">
            <div className="context-section-heading">
              <span>Contexto actual</span>
              <small>Organiza la conversación</small>
            </div>
            <div className="context-grid">
              <label>
                Area
                <select onChange={(event) => onAreaChange(event.target.value || null)} value={selectedAreaId ?? ""}>
                  {areas.map((area) => (
                    <option key={area.id} value={area.id}>{area.name}</option>
                  ))}
                </select>
              </label>

              <label>
                Proyecto
                <select onChange={(event) => onProjectChange(event.target.value || null)} value={selectedProjectId ?? ""}>
                  {projects.length === 0 ? <option value="">Sin proyectos</option> : null}
                  {projects.map((project) => (
                    <option key={project.id} value={project.id}>{project.name}</option>
                  ))}
                </select>
              </label>
            </div>
          </section> : null}

          {activeTab === "model" ? <>
          <section className="context-section provider-section">
            <div className="context-section-heading">
              <span>Modelo IA</span>
              <small>Elige cómo responde Airi</small>
            </div>
            <label className="mode-select">
              Proveedor
              <select onChange={(event) => onAiModeChange(event.target.value as AiMode)} value={aiMode}>
                <option value="auto">Auto</option>
                <option value="gemini">Gemini</option>
                <option value="ollama">Ollama local</option>
                <option value="mock">Mock</option>
                <option disabled value="codex">Codex (futuro)</option>
                <option disabled value="claude">Claude (futuro)</option>
              </select>
            </label>
          </section>

          <section className="context-section voice-section">
            <div className="context-section-heading">
              <span>Voz</span>
              <small>ElevenLabs</small>
            </div>
            <label className="voice-toggle">
              <span className="voice-label">Voz <small>{ttsEnabled ? "Activada" : "Desactivada"}</small></span>
              <input
                checked={ttsEnabled}
                onChange={(event) => onTtsEnabledChange(event.target.checked)}
                type="checkbox"
              />
            </label>
          </section>
          <section className="gaming-mode-card" aria-label="Modo juego">
            <label className="voice-toggle gaming-mode-toggle">
              <span className="voice-label">Modo juego <small>{gamingMode ? "Activo" : "Inactivo"}</small></span>
              <input checked={gamingMode} onChange={(event) => onGamingModeChange(event.target.checked)} type="checkbox" />
            </label>
            <p>Evita que Airi robe el foco mientras juegas.</p>
            <small>{hotkey === "Unavailable" ? "Hotkey global no disponible" : `Hotkey: ${hotkey === "Scroll Lock" ? "Bloq Despl / Scroll Lock" : hotkey}`}</small>
          </section>
          </> : null}

          {activeTab === "dev" ? <>
          <section className="context-section views-section">
            <div className="context-section-heading">
              <span>Accesos rápidos</span>
              <small>Próximamente</small>
            </div>
            <div className="compact-tabs" aria-label="Vistas pendientes">
              {tabs.map((tab) => {
                const Icon = tab.icon;
                return (
                  <button key={tab.id} type="button" title={tab.label}>
                    <Icon aria-hidden="true" />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>
          </section>
          {import.meta.env.DEV && onAvatarStatePreview ? (
            <section className="avatar-test-panel" aria-label="Probar avatar">
              <div className="avatar-test-title">Probar avatar</div>
              <div className="avatar-test-buttons">
                {SUPPORTED_AVATAR_STATES.map((state) => (
                  <button key={state} type="button" onClick={() => onAvatarStatePreview(state)}>
                    {state}
                  </button>
                ))}
              </div>
            </section>
          ) : null}
          {import.meta.env.DEV && onPttDebug ? (
            <section className="avatar-test-panel" aria-label="Probar evento PTT">
              <div className="avatar-test-title">Diagnóstico PTT</div>
              <button type="button" onClick={onPttDebug}>Probar evento PTT</button>
            </section>
          ) : null}
          </> : null}

          {activeTab === "memory" ? <>
          <section className="memory-box" aria-label="Memorias globales">
            <div>
              <div className="memory-title">Memoria global</div>
              <p className="memory-copy">Datos y preferencias generales de Angel/Faxe.</p>
            </div>
            <form className="mini-form" onSubmit={onCreateGlobalMemory}>
              <input
                aria-label="Nueva memoria global"
                onChange={(event) => onNewGlobalMemoryContentChange(event.target.value)}
                placeholder="Guardar preferencia global..."
                value={newGlobalMemoryContent}
              />
              <button className="icon-button primary" type="submit" title="Guardar memoria global">
                <Plus aria-hidden="true" />
              </button>
            </form>
            <div className="memory-list">
              {globalMemories.length === 0 ? <span className="empty-memory">Sin memorias globales todavia.</span> : null}
              {globalMemories.map((memory) => (
                <article className="memory-item" key={memory.id}>
                  <p>{memory.content}</p>
                  <button type="button" title="Eliminar memoria global" onClick={() => onDeleteGlobalMemory(memory.id)}>
                    <Trash2 aria-hidden="true" />
                  </button>
                </article>
              ))}
            </div>
          </section>

          <section className="memory-box" aria-label="Memorias del contexto actual">
            <div>
              <div className="memory-title">Memoria del contexto</div>
              <p className="memory-copy">Notas del area/proyecto actual.</p>
            </div>
            <form className="mini-form" onSubmit={onCreateMemory}>
              <input
                aria-label="Nueva memoria del contexto"
                onChange={(event) => onNewMemoryContentChange(event.target.value)}
                placeholder="Guardar nota del contexto..."
                value={newMemoryContent}
              />
              <button className="icon-button primary" type="submit" title="Guardar memoria del contexto">
                <Plus aria-hidden="true" />
              </button>
            </form>
            <div className="memory-list">
              {memories.length === 0 ? <span className="empty-memory">Sin memorias del contexto actual.</span> : null}
              {memories.map((memory) => (
                <article className="memory-item" key={memory.id}>
                  <p>{memory.content}</p>
                  <button type="button" title="Eliminar memoria del contexto" onClick={() => onDeleteMemory(memory.id)}>
                    <Trash2 aria-hidden="true" />
                  </button>
                </article>
              ))}
            </div>
          </section>
          </> : null}

          {activeTab === "activity" ? <ActionHistory events={actionEvents} /> : null}

          {activeTab === "context" ? <details className="create-context-details">
            <summary>Crear area o proyecto</summary>
            <form className="mini-form" onSubmit={onCreateArea}>
              <input
                aria-label="Nueva area"
                onChange={(event) => onNewAreaNameChange(event.target.value)}
                placeholder="Nueva area"
                value={newAreaName}
              />
              <button className="icon-button primary" type="submit" title="Crear area">
                <Plus aria-hidden="true" />
              </button>
            </form>
            <form className="mini-form" onSubmit={onCreateProject}>
              <input
                aria-label="Nuevo proyecto"
                disabled={!selectedAreaId}
                onChange={(event) => onNewProjectNameChange(event.target.value)}
                placeholder="Nuevo proyecto"
                value={newProjectName}
              />
              <button className="icon-button primary" disabled={!selectedAreaId} type="submit" title="Crear proyecto">
                <Plus aria-hidden="true" />
              </button>
            </form>
          </details> : null}
          </div>
        </div>
      ) : null}
    </section>
  );
}

