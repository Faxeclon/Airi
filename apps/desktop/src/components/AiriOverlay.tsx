import type { FormEvent } from "react";
import { AvatarWidget } from "./AvatarWidget";
import { ContextPanel } from "./ContextPanel";
import { LastResponse } from "./LastResponse";
import { QuickInput } from "./QuickInput";
import type { OverlayAvatarState } from "../types/avatar";
import type { AiMode, AreaResponse, ChatEntry, ProjectResponse } from "../types/context";

type AiriOverlayProps = {
  areas: AreaResponse[];
  projects: ProjectResponse[];
  selectedAreaId: string | null;
  selectedProjectId: string | null;
  selectedAreaName: string;
  selectedProjectName: string;
  aiMode: AiMode;
  newAreaName: string;
  newProjectName: string;
  draft: string;
  lastResponse: ChatEntry | null;
  avatarState: OverlayAvatarState;
  error: string | null;
  contextExpanded: boolean;
  onToggleContext: () => void;
  onAreaChange: (areaId: string | null) => void;
  onProjectChange: (projectId: string | null) => void;
  onAiModeChange: (mode: AiMode) => void;
  onNewAreaNameChange: (value: string) => void;
  onNewProjectNameChange: (value: string) => void;
  onDraftChange: (value: string) => void;
  onCreateArea: (event: FormEvent<HTMLFormElement>) => void;
  onCreateProject: (event: FormEvent<HTMLFormElement>) => void;
  onSendMessage: (event: FormEvent<HTMLFormElement>) => void;
};

export function AiriOverlay({
  areas,
  projects,
  selectedAreaId,
  selectedProjectId,
  selectedAreaName,
  selectedProjectName,
  aiMode,
  newAreaName,
  newProjectName,
  draft,
  lastResponse,
  avatarState,
  error,
  contextExpanded,
  onToggleContext,
  onAreaChange,
  onProjectChange,
  onAiModeChange,
  onNewAreaNameChange,
  onNewProjectNameChange,
  onDraftChange,
  onCreateArea,
  onCreateProject,
  onSendMessage,
}: AiriOverlayProps) {
  return (
    <main className="overlay-stage">
      <section className="airi-overlay" aria-label="Airi Overlay">
        <AvatarWidget state={avatarState} />
        <div className="overlay-surface">
          <div className="overlay-header">
            <div>
              <strong>Airi</strong>
              <span>{selectedAreaName} · {selectedProjectName}</span>
            </div>
            <span className={`state-chip state-${avatarState}`}>{avatarState}</span>
          </div>

          <LastResponse lastResponse={lastResponse} status={avatarState} error={error} />

          <QuickInput
            avatarState={avatarState}
            draft={draft}
            onDraftChange={onDraftChange}
            onSubmit={onSendMessage}
          />

          <ContextPanel
            aiMode={aiMode}
            areas={areas}
            expanded={contextExpanded}
            newAreaName={newAreaName}
            newProjectName={newProjectName}
            onAiModeChange={onAiModeChange}
            onAreaChange={onAreaChange}
            onCreateArea={onCreateArea}
            onCreateProject={onCreateProject}
            onNewAreaNameChange={onNewAreaNameChange}
            onNewProjectNameChange={onNewProjectNameChange}
            onProjectChange={onProjectChange}
            onToggle={onToggleContext}
            projects={projects}
            selectedAreaId={selectedAreaId}
            selectedAreaName={selectedAreaName}
            selectedProjectId={selectedProjectId}
            selectedProjectName={selectedProjectName}
          />
        </div>
      </section>
    </main>
  );
}