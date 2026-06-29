declare module "untitled-pixi-live2d-engine/cubism" {
  import type { Container } from "pixi.js";

  export type Live2DModelInstance = Container & {
    width: number;
    height: number;
    anchor?: { set: (x: number, y?: number) => void };
    position: { set: (x: number, y?: number) => void };
    scale: { set: (x: number, y?: number) => void };
    destroy: (options?: { children?: boolean; texture?: boolean; baseTexture?: boolean }) => void;
  };

  export const Live2DPlugin: unknown;
  export function configureCubismSDK(config?: { memorySizeMB?: number }): void;

  export class Live2DModel {
    static from(
      source: string,
      options?: { autoInteract?: boolean; autoUpdate?: boolean; ticker?: unknown },
    ): Promise<Live2DModelInstance>;
  }
}
