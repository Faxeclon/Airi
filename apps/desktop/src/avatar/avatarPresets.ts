export type Live2DPresetName = "full" | "portrait" | "face";

export type Live2DPlacementPreset = {
  scale: number;
  x: number;
  y: number;
};

export const LIVE2D_BASE_HOST_SIZE = 166;
export const LIVE2D_DEFAULT_PRESET: Live2DPresetName = "portrait";

export const LIVE2D_PRESETS: Record<Live2DPresetName, Live2DPlacementPreset> = {
  full: { scale: 0.045, x: 83, y: 76 },
  portrait: { scale: 0.075, x: 83, y: 150 },
  face: { scale: 0.105, x: 83, y: 215 },
};
