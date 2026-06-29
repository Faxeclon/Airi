import type { FormEvent } from "react";
import { AvatarWidget } from "./AvatarWidget";
import { ContextPanel } from "./ContextPanel";
import { LastResponse } from "./LastResponse";
import { QuickInput } from "./QuickInput";
import type { OverlayAvatarState } from "../types/avatar";
import type { AiMode, AreaResponse, ChatEntry, MemoryResponse, ProjectResponse } from "../types/context";

type AiriOverlayProps = {
  areas: AreaResponse[];
  isSending: boolean;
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
  draft: string;
  lastResponse: ChatEntry | null;
  avatarState: OverlayAvatarState;
  error: string | null;
  contextExpanded: boolean;
  onToggleContext: () => void;
  onAreaChange: (areaId: string | null) => void;
  onProjectChange: (projectId: string | null) => void;
  onAiModeChange: (mode: AiMode) => void;
  onAvatarStatePreview?: (state: OverlayAvatarState) => void;
  onNewAreaNameChange: (value: string) => void;
  onNewProjectNameChange: (value: string) => void;
  onNewMemoryContentChange: (value: string) => void;
  onDraftChange: (value: string) => void;
  onCreateArea: (event: FormEvent<HTMLFormElement>) => void;
  onCreateProject: (event: FormEvent<HTMLFormElement>) => void;
  onCreateMemory: (event: FormEvent<HTMLFormElement>) => void;
  onDeleteMemory: (memoryId: string) => void;
  onSendMessage: (event: FormEvent<HTMLFormElement>) => void;
};

export function AiriOverlay({
  areas,
  isSending,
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
  draft,
  lastResponse,
  avatarState,
  error,
  contextExpanded,
  onToggleContext,
  onAreaChange,
  onProjectChange,
  onAiModeChange,
  onAvatarStatePreview,
  onNewAreaNameChange,
  onNewProjectNameChange,
  onNewMemoryContentChange,
  onDraftChange,
  onCreateArea,
  onCreateProject,
  onCreateMemory,
  onDeleteMemory,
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
              <span>{selectedAreaName} / {selectedProjectName}</span>
            </div>
            <span className={`state-chip state-${avatarState}`}>{avatarState}</span>
          </div>

          <LastResponse lastResponse={lastResponse} status={avatarState} error={error} />

          <QuickInput
            avatarState={avatarState}
            draft={draft}
            isSending={isSending}
            onDraftChange={onDraftChange}
            onSubmit={onSendMessage}
          />

          <ContextPanel
            aiMode={aiMode}
            areas={areas}
            expanded={contextExpanded}
            memories={memories}
            newAreaName={newAreaName}
            newMemoryContent={newMemoryContent}
            newProjectName={newProjectName}
            onAiModeChange={onAiModeChange}
            onAvatarStatePreview={onAvatarStatePreview}
            onAreaChange={onAreaChange}
            onCreateArea={onCreateArea}
            onCreateMemory={onCreateMemory}
            onCreateProject={onCreateProject}
            onDeleteMemory={onDeleteMemory}
            onNewAreaNameChange={onNewAreaNameChange}
            onNewMemoryContentChange={onNewMemoryContentChange}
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