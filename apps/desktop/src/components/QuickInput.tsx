import { Mic, SendHorizontal } from "lucide-react";
import type { FormEvent } from "react";
import type { OverlayAvatarState } from "../types/avatar";

type QuickInputProps = {
  draft: string;
  isSending: boolean;
  avatarState: OverlayAvatarState;
  onDraftChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
};

export function QuickInput({
  draft,
  isSending,
  avatarState,
  onDraftChange,
  onSubmit,
}: QuickInputProps) {
  const isThinking = avatarState === "thinking";
  const isLocked = isSending || isThinking;

  return (
    <form className="quick-input" onSubmit={onSubmit} aria-busy={isLocked}>
      <input
        aria-label="Mensaje rapido"
        disabled={isLocked}
        onChange={(event) => onDraftChange(event.target.value)}
        placeholder={isLocked ? "Airi esta pensando..." : "Dile algo a Airi..."}
        value={draft}
      />

      <button
        className="icon-button ghost"
        disabled
        type="button"
        title="Microfono pendiente"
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