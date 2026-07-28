import type { FormEvent } from "react";
import { AvatarWidget } from "./AvatarWidget";
import { ContextPanel } from "./ContextPanel";
import { LastResponse } from "./LastResponse";
import { QuickInput } from "./QuickInput";
import type { OverlayAvatarState } from "../types/avatar";
import type { ActionEvent, AiMode, AreaResponse, ChatEntry, HotkeyConfig, MemoryResponse, PendingVoiceCommand, ProjectResponse } from "../types/context";

type AiriOverlayProps = {
  areas: AreaResponse[];
  isSending: boolean;
  isRecording: boolean;
  isTranscribing: boolean;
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
  draft: string;
  lastResponse: ChatEntry | null;
  pendingVoiceCommand: PendingVoiceCommand | null;
  avatarState: OverlayAvatarState;
  error: string | null;
  contextExpanded: boolean;
  onToggleContext: () => void;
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
  onDraftChange: (value: string) => void;
  onToggleRecording: () => void;
  onCreateArea: (event: FormEvent<HTMLFormElement>) => void;
  onCreateProject: (event: FormEvent<HTMLFormElement>) => void;
  onCreateMemory: (event: FormEvent<HTMLFormElement>) => void;
  onCreateGlobalMemory: (event: FormEvent<HTMLFormElement>) => void;
  onDeleteMemory: (memoryId: string) => void;
  onDeleteGlobalMemory: (memoryId: string) => void;
  onSendMessage: (event: FormEvent<HTMLFormElement>) => void;
  onUsePendingVoiceCommand: () => void;
  onDiscardPendingVoiceCommand: () => void;
};

export function AiriOverlay({
  areas,
  isSending,
  isRecording,
  isTranscribing,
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
  draft,
  lastResponse,
  pendingVoiceCommand,
  avatarState,
  error,
  contextExpanded,
  onToggleContext,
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
  onDraftChange,
  onToggleRecording,
  onCreateArea,
  onCreateProject,
  onCreateMemory,
  onCreateGlobalMemory,
  onDeleteMemory,
  onDeleteGlobalMemory,
  onSendMessage,
  onUsePendingVoiceCommand,
  onDiscardPendingVoiceCommand,
}: AiriOverlayProps) {
  return (
    <main className="overlay-stage">
      <section className={`airi-overlay ${contextExpanded ? "context-open" : ""}`} aria-label="Airi Overlay">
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

          {pendingVoiceCommand ? (
            <section className="pending-voice-command" aria-label="Comando de voz pendiente">
              <div>
                <strong>Comando de voz pendiente</strong>
                <p>{pendingVoiceCommand.text}</p>
              </div>
              <div className="pending-voice-actions">
                <button type="button" onClick={onUsePendingVoiceCommand}>Usar</button>
                <button type="button" onClick={onDiscardPendingVoiceCommand}>Descartar</button>
              </div>
            </section>
          ) : null}

          <QuickInput
            avatarState={avatarState}
            draft={draft}
            isSending={isSending}
            isRecording={isRecording}
            isTranscribing={isTranscribing}
            onDraftChange={onDraftChange}
            onToggleRecording={onToggleRecording}
            onSubmit={onSendMessage}
          />

          <ContextPanel
            aiMode={aiMode}
            ttsEnabled={ttsEnabled}
            areas={areas}
            expanded={contextExpanded}
            globalMemories={globalMemories}
            actionEvents={actionEvents}
            gamingMode={gamingMode}
            hotkey={hotkey}
            memories={memories}
            newAreaName={newAreaName}
            newGlobalMemoryContent={newGlobalMemoryContent}
            newMemoryContent={newMemoryContent}
            newProjectName={newProjectName}
            onAiModeChange={onAiModeChange}
            onGamingModeChange={onGamingModeChange}
            onAvatarStatePreview={onAvatarStatePreview}
            onPttDebug={onPttDebug}
            onAreaChange={onAreaChange}
            onCreateArea={onCreateArea}
            onCreateGlobalMemory={onCreateGlobalMemory}
            onCreateMemory={onCreateMemory}
            onCreateProject={onCreateProject}
            onDeleteGlobalMemory={onDeleteGlobalMemory}
            onDeleteMemory={onDeleteMemory}
            onNewAreaNameChange={onNewAreaNameChange}
            onNewGlobalMemoryContentChange={onNewGlobalMemoryContentChange}
            onNewMemoryContentChange={onNewMemoryContentChange}
            onNewProjectNameChange={onNewProjectNameChange}
            onProjectChange={onProjectChange}
            onToggle={onToggleContext}
            onTtsEnabledChange={onTtsEnabledChange}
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
