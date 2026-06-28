import type { AvatarState } from "@airi/shared-types";

export type OverlayAvatarState = Extract<AvatarState, "idle" | "thinking" | "success" | "error">;