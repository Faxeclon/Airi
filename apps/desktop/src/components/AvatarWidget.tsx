import { useState } from "react";
import type { OverlayAvatarState } from "../types/avatar";
import { Live2DAvatar } from "./Live2DAvatar";

type AvatarWidgetProps = {
  state: OverlayAvatarState;
};

export function PlaceholderAvatar({ state }: AvatarWidgetProps) {
  return (
    <div className={`placeholder-avatar avatar-${state}`} aria-hidden="true">
      <div className="avatar-halo" />
      <div className="avatar-hair avatar-hair-back" />
      <div className="avatar-head">
        <span className="avatar-bang avatar-bang-left" />
        <span className="avatar-bang avatar-bang-right" />
        <span className="avatar-eye avatar-eye-left" />
        <span className="avatar-eye avatar-eye-right" />
        <span className="avatar-cheek avatar-cheek-left" />
        <span className="avatar-cheek avatar-cheek-right" />
        <span className="avatar-mouth" />
      </div>
      <div className="avatar-neck" />
      <div className="avatar-body">
        <span className="avatar-ribbon" />
      </div>
      <div className="avatar-status-dot" />
    </div>
  );
}

export function AvatarWidget({ state }: AvatarWidgetProps) {
  const [live2dFailed, setLive2dFailed] = useState(false);

  return (
    <section className="avatar-widget" aria-label="Avatar de Airi">
      {live2dFailed ? (
        <PlaceholderAvatar state={state} />
      ) : (
        <Live2DAvatar state={state} onLoadError={() => setLive2dFailed(true)} />
      )}
      <div className="avatar-caption">
        <strong>Airi</strong>
        <span>{state}</span>
      </div>
    </section>
  );
}

// TODO: Replace PlaceholderAvatar fallback with AnimatedSpriteAvatar if Live2D is unavailable.
