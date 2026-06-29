import { Brain, ChevronDown, Code2, ListTodo, Plus, ScrollText, Trash2 } from "lucide-react";
import type { FormEvent } from "react";
import { SUPPORTED_AVATAR_STATES } from "../avatar/avatarStates";
import type { OverlayAvatarState } from "../types/avatar";
import type { AiMode, AreaResponse, MemoryResponse, ProjectResponse } from "../types/context";

type ContextPanelProps = {
  expanded: boolean;
  areas: AreaResponse[];
  projects: ProjectResponse[];
  memories: MemoryResponse[];
  selectedAreaId: string | null;
  selectedProjectId: string | null;
  selectedAreaName: string;
  selectedProjectName: string;
  aiMode: AiMode;
  newAreaName: string;
  newProjectName: string;
  newMemoryContent: string;
  onToggle: () => void;
  onAreaChange: (areaId: string | null) => void;
  onProjectChange: (projectId: string | null) => void;
  onAiModeChange: (mode: AiMode) => void;
  onAvatarStatePreview?: (state: OverlayAvatarState) => void;
  onNewAreaNameChange: (value: string) => void;
  onNewProjectNameChange: (value: string) => void;
  onNewMemoryContentChange: (value: string) => void;
  onCreateArea: (event: FormEvent<HTMLFormElement>) => void;
  onCreateProject: (event: FormEvent<HTMLFormElement>) => void;
  onCreateMemory: (event: FormEvent<HTMLFormElement>) => void;
  onDeleteMemory: (memoryId: string) => void;
};

const tabs = [
  { id: "memory", label: "Memoria", icon: Brain },
  { id: "code", label: "Codigo", icon: Code2 },
  { id: "logs", label: "Logs", icon: ScrollText },
  { id: "tasks", label: "Tareas", icon: ListTodo },
];

export function ContextPanel({
  expanded,
  areas,
  projects,
  memories,
  selectedAreaId,
  selectedProjectId,
  selectedAreaName,
  selectedProjectName,
  aiMode,
  newAreaName,
  newProjectName,
  newMemoryContent,
  onToggle,
  onAreaChange,
  onProjectChange,
  onAiModeChange,
  onAvatarStatePreview,
  onNewAreaNameChange,
  onNewProjectNameChange,
  onNewMemoryContentChange,
  onCreateArea,
  onCreateProject,
  onCreateMemory,
  onDeleteMemory,
}: ContextPanelProps) {
  return (
    <section className={`context-panel ${expanded ? "expanded" : ""}`} aria-label="Contexto de Airi">
      <button className="context-toggle" onClick={onToggle} type="button">
        <span>{selectedAreaName} / {selectedProjectName}</span>
        <ChevronDown aria-hidden="true" />
      </button>

      {expanded ? (
        <div className="context-drawer context-content">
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

          <label className="mode-select">
            Modo IA
            <select onChange={(event) => onAiModeChange(event.target.value as AiMode)} value={aiMode}>
              <option value="auto">Auto</option>
              <option value="gemini">Gemini</option>
              <option value="mock">Mock</option>
              <option disabled value="codex">Codex (futuro)</option>
              <option disabled value="claude">Claude (futuro)</option>
            </select>
          </label>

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

          <section className="memory-box" aria-label="Memorias recientes">
            <div className="memory-title">Memoria local</div>
            <form className="mini-form" onSubmit={onCreateMemory}>
              <input
                aria-label="Nueva memoria"
                onChange={(event) => onNewMemoryContentChange(event.target.value)}
                placeholder="Guardar una nota..."
                value={newMemoryContent}
              />
              <button className="icon-button primary" type="submit" title="Guardar memoria">
                <Plus aria-hidden="true" />
              </button>
            </form>
            <div className="memory-list">
              {memories.length === 0 ? <span className="empty-memory">Sin memorias todavia.</span> : null}
              {memories.map((memory) => (
                <article className="memory-item" key={memory.id}>
                  <p>{memory.content}</p>
                  <button type="button" title="Eliminar memoria" onClick={() => onDeleteMemory(memory.id)}>
                    <Trash2 aria-hidden="true" />
                  </button>
                </article>
              ))}
            </div>
          </section>

          <details className="create-context-details">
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
          </details>
        </div>
      ) : null}
    </section>
  );
}

