import type { OverlayAvatarState } from "../types/avatar";

type AvatarWidgetProps = {
  state: OverlayAvatarState;
};

export function PlaceholderAvatar({ state }: AvatarWidgetProps) {
  return (
    <div className={`placeholder-avatar avatar-${state}`} aria-hidden="true">
      <div className="avatar-halo" />
      <div className="avatar-head">
        <span className="avatar-eye avatar-eye-left" />
        <span className="avatar-eye avatar-eye-right" />
        <span className="avatar-mouth" />
      </div>
      <div className="avatar-body" />
    </div>
  );
}

export function AvatarWidget({ state }: AvatarWidgetProps) {
  return (
    <section className="avatar-widget" aria-label="Avatar de Airi">
      <PlaceholderAvatar state={state} />
      <div className="avatar-caption">
        <strong>Airi</strong>
        <span>{state}</span>
      </div>
    </section>
  );
}

// TODO: Replace PlaceholderAvatar with Live2DAvatar or AnimatedSpriteAvatar.