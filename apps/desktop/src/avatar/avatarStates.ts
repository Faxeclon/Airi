import type { OverlayAvatarState } from "../types/avatar";

export type AvatarMotionConfig = {
  group: string;
  index: number;
  priority: number;
  stopBeforePlay: boolean;
  delayAfterStopMs: number;
};

export type AvatarStateDefinition = {
  className: `avatar-${OverlayAvatarState}`;
  label: string;
  motion: AvatarMotionConfig;
  expressions: string[];
};

/**
 * Mapeo real para el modelo Haru usado por Airi.
 *
 * Grupo disponible en el model3.json:
 * Motions: { "": [...] }
 *
 * Índices revisados manualmente:
 * 0  = saludo recepción, manos abajo
 * 1  = saludo + afirmación leve
 * 2  = mentalizarse / iniciar tarea
 * 3  = brazos cruzados, calma, asiente leve
 * 5  = speaking / hablando
 * 11 = negación suave
 * 12 = negación fuerte
 * 13 = acercarse para escuchar
 * 20 = pensativa con manos en la cara
 * 21 = saltos de alegría
 * 22 = acercarse y sonreír
 */
export const SUPPORTED_AVATAR_STATES: OverlayAvatarState[] = [
  "idle",
  "thinking",
  "success",
  "error",
  "listening",
  "speaking",
  "coding",
  "warning",
];

export const AVATAR_STATE_DEFINITIONS: Record<OverlayAvatarState, AvatarStateDefinition> = {
  idle: {
    className: "avatar-idle",
    label: "Idle",
    motion: {
      group: "",
      index: 3,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 100,
    },
    expressions: ["normal", "idle", "default"],
  },
  thinking: {
    className: "avatar-thinking",
    label: "Thinking",
    motion: {
      group: "",
      index: 20,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 120,
    },
    expressions: ["thinking", "serious", "normal"],
  },
  success: {
    className: "avatar-success",
    label: "Success",
    motion: {
      group: "",
      index: 22,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 120,
    },
    expressions: ["happy", "smile", "success", "normal"],
  },
  error: {
    className: "avatar-error",
    label: "Error",
    motion: {
      group: "",
      index: 11,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 120,
    },
    expressions: ["sad", "angry", "error", "normal"],
  },
  listening: {
    className: "avatar-listening",
    label: "Listening",
    motion: {
      group: "",
      index: 13,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 120,
    },
    expressions: ["curious", "listening", "normal"],
  },
  speaking: {
    className: "avatar-speaking",
    label: "Speaking",
    motion: {
      // TTS uses the calm idle motion; CSS provides the speaking presence.
      group: "",
      index: 3,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 100,
    },
    expressions: ["normal", "idle", "default"],
  },
  coding: {
    className: "avatar-coding",
    label: "Coding",
    motion: {
      group: "",
      index: 2,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 120,
    },
    expressions: ["serious", "thinking", "normal"],
  },
  warning: {
    className: "avatar-warning",
    label: "Warning",
    motion: {
      group: "",
      index: 12,
      priority: 3,
      stopBeforePlay: true,
      delayAfterStopMs: 120,
    },
    expressions: ["surprised", "sad", "normal"],
  },
};

export const AVATAR_EXTRA_MOTIONS = {
  greeting: {
    group: "",
    index: 0,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
  affirm: {
    group: "",
    index: 1,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
  happyBig: {
    group: "",
    index: 21,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
  happySoft: {
    group: "",
    index: 22,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
  surprised: {
    group: "",
    index: 10,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
  playful: {
    group: "",
    index: 15,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
  shy: {
    group: "",
    index: 18,
    priority: 3,
    stopBeforePlay: true,
    delayAfterStopMs: 120,
  },
} as const;

export function getAvatarStateDefinition(state: OverlayAvatarState): AvatarStateDefinition {
  return AVATAR_STATE_DEFINITIONS[state];
}