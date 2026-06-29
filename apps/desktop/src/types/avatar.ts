import type { AvatarState } from "@airi/shared-types";

export type OverlayAvatarState = Extract<
  AvatarState,
  "idle" | "listening" | "thinking" | "coding" | "warning" | "success" | "error"
>;
