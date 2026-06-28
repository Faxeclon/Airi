import { Mic, SendHorizontal } from "lucide-react";
import type { FormEvent } from "react";
import type { OverlayAvatarState } from "../types/avatar";

type QuickInputProps = {
  draft: string;
  disabled?: boolean;
  avatarState: OverlayAvatarState;
  onDraftChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
};

export function QuickInput({
  draft,
  disabled = false,
  avatarState,
  onDraftChange,
  onSubmit,
}: QuickInputProps) {
  const isThinking = avatarState === "thinking";

  return (
    <form className="quick-input" onSubmit={onSubmit}>
      <input
        aria-label="Mensaje rapido"
        disabled={disabled || isThinking}
        onChange={(event) => onDraftChange(event.target.value)}
        placeholder={isThinking ? "Airi esta pensando..." : "Dile algo a Airi..."}
        value={draft}
      />
      <button className="icon-button ghost" disabled type="button" title="Microfono pendiente">
        <Mic aria-hidden="true" />
      </button>
      <button className="icon-button primary" disabled={disabled || isThinking || !draft.trim()} type="submit" title="Enviar">
        <SendHorizontal aria-hidden="true" />
      </button>
    </form>
  );
}