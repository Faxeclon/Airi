import type { OverlayAvatarState } from "../types/avatar";

export type AvatarMotionTarget = {
  motionGroups: string[];
  expressions: string[];
};

export type AvatarStateDefinition = AvatarMotionTarget & {
  className: `avatar-${OverlayAvatarState}`;
  label: string;
};

export const SUPPORTED_AVATAR_STATES: OverlayAvatarState[] = [
  "idle",
  "thinking",
  "success",
  "error",
  "listening",
  "coding",
  "warning",
];

export const AVATAR_STATE_DEFINITIONS: Record<OverlayAvatarState, AvatarStateDefinition> = {
  idle: {
    className: "avatar-idle",
    label: "Idle",
    motionGroups: ["Idle", "idle"],
    expressions: ["normal", "idle", "default"],
  },
  thinking: {
    className: "avatar-thinking",
    label: "Thinking",
    motionGroups: ["Thinking", "TapBody", "Idle", "thinking"],
    expressions: ["thinking", "serious", "normal"],
  },
  success: {
    className: "avatar-success",
    label: "Success",
    motionGroups: ["Happy", "TapBody", "Idle", "success"],
    expressions: ["happy", "smile", "success", "normal"],
  },
  error: {
    className: "avatar-error",
    label: "Error",
    motionGroups: ["Error", "Shake", "Idle", "error"],
    expressions: ["sad", "angry", "error", "normal"],
  },
  listening: {
    className: "avatar-listening",
    label: "Listening",
    motionGroups: ["Listening", "TapBody", "Idle", "listening"],
    expressions: ["curious", "listening", "normal"],
  },
  coding: {
    className: "avatar-coding",
    label: "Coding",
    motionGroups: ["Coding", "Thinking", "Idle", "coding"],
    expressions: ["serious", "thinking", "normal"],
  },
  warning: {
    className: "avatar-warning",
    label: "Warning",
    motionGroups: ["Warning", "Error", "Idle", "warning"],
    expressions: ["surprised", "sad", "normal"],
  },
};

export function getAvatarStateDefinition(state: OverlayAvatarState): AvatarStateDefinition {
  return AVATAR_STATE_DEFINITIONS[state];
}
