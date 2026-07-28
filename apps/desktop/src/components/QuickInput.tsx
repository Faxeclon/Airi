import { Mic, SendHorizontal } from "lucide-react";
import type { FormEvent } from "react";
import type { OverlayAvatarState } from "../types/avatar";

type QuickInputProps = {
  draft: string;
  isSending: boolean;
  isRecording: boolean;
  isTranscribing: boolean;
  avatarState: OverlayAvatarState;
  onDraftChange: (value: string) => void;
  onToggleRecording: () => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
};

export function QuickInput({
  draft,
  isSending,
  isRecording,
  isTranscribing,
  avatarState,
  onDraftChange,
  onToggleRecording,
  onSubmit,
}: QuickInputProps) {
  const isThinking = avatarState === "thinking";
  const isLocked = isSending || isThinking || isTranscribing || isRecording;
  const isMicLocked = isSending || isThinking || isTranscribing;
  const inputPlaceholder = isRecording
    ? "Escuchando..."
    : isTranscribing
      ? "Transcribiendo..."
      : isLocked
        ? "Airi esta pensando..."
        : "Dile algo a Airi...";

  return (
    <form className="quick-input" onSubmit={onSubmit} aria-busy={isLocked}>
      <input
        aria-label="Mensaje rapido"
        disabled={isLocked}
        onChange={(event) => onDraftChange(event.target.value)}
        placeholder={inputPlaceholder}
        value={draft}
      />

      <button
        className={`icon-button ghost ${isRecording ? "recording" : ""}`}
        disabled={isMicLocked && !isRecording}
        onClick={onToggleRecording}
        type="button"
        title={isRecording ? "Detener grabacion" : "Grabar voz"}
        aria-label={isRecording ? "Detener grabacion" : "Grabar voz"}
        aria-pressed={isRecording}
      >
        <Mic aria-hidden="true" />
      </button>

      <button
        className="icon-button primary"
        disabled={isLocked || !draft.trim()}
        type="submit"
        title="Enviar"
      >
        <SendHorizontal aria-hidden="true" />
      </button>
    </form>
  );
}
