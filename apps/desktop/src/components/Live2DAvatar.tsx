import { useEffect, useMemo, useRef, useState } from "react";
import type * as PIXIType from "pixi.js";
import { LIVE2D_BASE_HOST_SIZE, LIVE2D_DEFAULT_PRESET, LIVE2D_PRESETS } from "../avatar/avatarPresets";
import { useAvatarStateController } from "../avatar/useAvatarStateController";
import type { OverlayAvatarState } from "../types/avatar";

export const DEFAULT_LIVE2D_MODEL_PATH = "haru_greeter_t05.model3.json";

const LIVE2D_MODEL_BASE_PATH = "/live2d/airi-generic/";
const CUBISM_CORE_PATH = "/live2d/live2dcubismcore.min.js";
const CUBISM_CORE_SCRIPT_ID = "airi-live2d-cubism-core";
const LIVE2D_DEBUG = false;
type Live2DAvatarProps = {
  state: OverlayAvatarState;
  modelPath?: string;
  onLoadError?: () => void;
};

type AssetStatus = "checking" | "ok" | "missing";
type BinaryStatus = "checking" | "ok" | "missing";
type RenderStatus = "checking" | "loading" | "ready" | "error";

type BoundsLike = {
  x?: number;
  y?: number;
  width: number;
  height: number;
};

type Live2DModelLike = PIXIType.Container & {
  width: number;
  height: number;
  x: number;
  y: number;
  alpha: number;
  visible: boolean;
  zIndex?: number;
  anchor?: { set: (x: number, y?: number) => void };
  position: { set: (x: number, y?: number) => void };
  scale: { x?: number; y?: number; set: (x: number, y?: number) => void };
  getBounds?: () => BoundsLike;
  getLocalBounds?: () => BoundsLike;
  motion?: (group: string, index?: number, priority?: number) => Promise<boolean> | boolean;
  expression?: (nameOrIndex?: string | number) => unknown;
  internalModel?: unknown;
  destroy: (options?: { children?: boolean; texture?: boolean; baseTexture?: boolean }) => void;
};

type PixiGraphicsLike = PIXIType.Container & {
  rect?: (x: number, y: number, width: number, height: number) => PixiGraphicsLike;
  fill?: (color: number | { color: number; alpha?: number }) => PixiGraphicsLike;
  clear?: () => PixiGraphicsLike;
  beginFill?: (color: number, alpha?: number) => PixiGraphicsLike;
  drawRect?: (x: number, y: number, width: number, height: number) => PixiGraphicsLike;
  endFill?: () => PixiGraphicsLike;
  destroy: () => void;
};

type Live2DEngineModule = {
  Live2DModel: {
    from: (source: string, options?: { autoInteract?: boolean; autoUpdate?: boolean; ticker?: unknown }) => Promise<Live2DModelLike>;
  };
  Live2DPlugin: unknown;
  configureCubismSDK?: (config?: { memorySizeMB?: number }) => void;
};

type Diagnostics = {
  host: string;
  canvas: string;
  model: string;
  bounds: string;
  scale: string;
  position: string;
  debug: string;
};

type FitResult = {
  beforeBounds: BoundsLike;
  afterBounds: BoundsLike;
  finalBounds: BoundsLike;
  scale: number;
  x: number;
  y: number;
};

type AiriLive2DDebug = {
  app: PIXIType.Application;
  model: Live2DModelLike;
  PIXI: typeof PIXIType;
  host: HTMLDivElement | null;
  canvas: HTMLCanvasElement | null;
  dump: () => unknown;
  set: (next: { x?: number; y?: number; scale?: number; alpha?: number; visible?: boolean }) => void;
  fit: () => void;
  testSquare: () => void;
  clearTestSquare: () => void;
  restoreModel: () => void;
};

declare global {
  interface Window {
    Live2DCubismCore?: unknown;
    __airiLive2D?: AiriLive2DDebug;
  }
}

let live2dPluginRegistered = false;

function resolveModelPath(modelPath: string): string {
  if (modelPath.startsWith("/") || modelPath.startsWith("http://") || modelPath.startsWith("https://")) {
    return modelPath;
  }

  return `${LIVE2D_MODEL_BASE_PATH}${modelPath}`;
}

async function checkAsset(path: string): Promise<AssetStatus> {
  try {
    const response = await fetch(path, { method: "HEAD", cache: "no-store" });
    if (response.ok) return "ok";
  } catch {
    // Vite static files support HEAD, but GET fallback keeps this robust in Tauri/dev.
  }

  try {
    const response = await fetch(path, { method: "GET", cache: "no-store" });
    return response.ok ? "ok" : "missing";
  } catch {
    return "missing";
  }
}

function loadScriptOnce(src: string, id: string): Promise<void> {
  if (window.Live2DCubismCore) return Promise.resolve();

  const existingScript = document.getElementById(id) as HTMLScriptElement | null;
  if (existingScript) {
    return new Promise((resolve, reject) => {
      existingScript.addEventListener("load", () => resolve(), { once: true });
      existingScript.addEventListener("error", () => reject(new Error(`Failed to load ${src}`)), { once: true });
    });
  }

  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.id = id;
    script.src = src;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error(`Failed to load ${src}`));
    document.head.appendChild(script);
  });
}

function statusLabel(status: AssetStatus | BinaryStatus): string {
  if (status === "checking") return "revisando";
  return status === "ok" ? "ok" : "falta";
}

function yesNo(value: boolean): string {
  return value ? "si" : "no";
}

function nextAnimationFrame(): Promise<void> {
  return new Promise((resolve) => requestAnimationFrame(() => resolve()));
}

function getModelBounds(model: Live2DModelLike): BoundsLike {
  try {
    const globalBounds = model.getBounds?.();
    if (globalBounds?.width && globalBounds.height) return globalBounds;
  } catch {
    // Some Pixi internals can throw before first render; fallback below is enough for diagnostics.
  }

  try {
    const localBounds = model.getLocalBounds?.();
    if (localBounds?.width && localBounds.height) return localBounds;
  } catch {
    // Fall back to width/height below.
  }

  const scaleX = model.scale.x || 1;
  const scaleY = model.scale.y || 1;
  return {
    x: 0,
    y: 0,
    width: model.width ? model.width / scaleX : 900,
    height: model.height ? model.height / scaleY : 1200,
  };
}

function fitModelToHost(model: Live2DModelLike, width: number, height: number): FitResult {
  model.visible = true;
  model.alpha = 1;
  model.anchor?.set(0.5, 0.5);
  model.scale.set(1, 1);
  model.position.set(0, 0);

  const beforeBounds = getModelBounds(model);
  const safeWidth = beforeBounds.width || model.width || 900;
  const safeHeight = beforeBounds.height || model.height || 1200;
  const scaleX = (width * 0.85) / safeWidth;
  const scaleY = (height * 0.95) / safeHeight;
  const scale = Math.min(scaleX, scaleY);

  model.scale.set(scale, scale);
  const afterBounds = getModelBounds(model);
  const x = width / 2 - ((afterBounds.x || 0) + afterBounds.width / 2);
  const y = height / 2 - ((afterBounds.y || 0) + afterBounds.height / 2) - height * 0.05;
  model.x = x;
  model.y = y;

  const finalBounds = getModelBounds(model);
  return { beforeBounds, afterBounds, finalBounds, scale, x, y };
}

function applyModelPreset(model: Live2DModelLike, width: number, height: number, presetName = LIVE2D_DEFAULT_PRESET): FitResult {
  const preset = LIVE2D_PRESETS[presetName];
  const widthRatio = width / LIVE2D_BASE_HOST_SIZE;
  const heightRatio = height / LIVE2D_BASE_HOST_SIZE;
  const beforeBounds = getModelBounds(model);
  const scale = preset.scale * Math.min(widthRatio, heightRatio);
  const x = preset.x * widthRatio;
  const y = preset.y * heightRatio;

  model.visible = true;
  model.alpha = 1;
  model.anchor?.set(0.5, 0.5);
  model.scale.set(scale, scale);
  model.x = x;
  model.y = y;

  const afterBounds = getModelBounds(model);
  return { beforeBounds, afterBounds, finalBounds: afterBounds, scale, x, y };
}

function createTestSquare(PIXI: typeof PIXIType): PixiGraphicsLike {
  const square = new PIXI.Graphics() as PixiGraphicsLike;
  square.zIndex = 10_000;

  const rect = square.rect;
  const fill = square.fill;
  if (rect && fill) {
    fill.call(rect.call(square, 12, 12, 52, 52), { color: 0xff3df2, alpha: 0.92 });
    return square;
  }

  square.beginFill?.(0xff3df2, 0.92);
  square.drawRect?.(12, 12, 52, 52);
  square.endFill?.();
  return square;
}

export function Live2DAvatar({
  state,
  modelPath = DEFAULT_LIVE2D_MODEL_PATH,
  onLoadError,
}: Live2DAvatarProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const appRef = useRef<PIXIType.Application | null>(null);
  const modelRef = useRef<Live2DModelLike | null>(null);
  const testSquareRef = useRef<PixiGraphicsLike | null>(null);
  const resizeObserverRef = useRef<ResizeObserver | null>(null);
  const [cubismCoreStatus, setCubismCoreStatus] = useState<AssetStatus>("checking");
  const [modelAssetStatus, setModelAssetStatus] = useState<AssetStatus>("checking");
  const [canvasStatus, setCanvasStatus] = useState<BinaryStatus>("checking");
  const [modelLoaded, setModelLoaded] = useState(false);
  const [renderStatus, setRenderStatus] = useState<RenderStatus>("checking");
  const [modelVersion, setModelVersion] = useState(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [diagnostics, setDiagnostics] = useState<Diagnostics>({
    host: "host: pendiente",
    canvas: "canvas: pendiente",
    model: "modelo: pendiente",
    bounds: "bounds: pendiente",
    scale: "scale: pendiente",
    position: "pos: pendiente",
    debug: "debug: pendiente",
  });
  const resolvedModelPath = useMemo(() => resolveModelPath(modelPath), [modelPath]);
  useAvatarStateController({
    state,
    modelRef,
    enabled: renderStatus === "ready",
    version: modelVersion,
  });

  useEffect(() => {
    if (!hostRef.current) return;
    const hostElement = hostRef.current;
    let cancelled = false;

    async function boot() {
      try {
        setCubismCoreStatus("checking");
        setModelAssetStatus("checking");
        setCanvasStatus("checking");
        setModelLoaded(false);
        setRenderStatus("checking");
        setModelVersion(0);
        setErrorMessage(null);
        setDiagnostics({
          host: `host: ${hostElement.clientWidth}x${hostElement.clientHeight}`,
          canvas: "canvas: pendiente",
          model: "modelo: pendiente",
          bounds: "bounds: pendiente",
          scale: "scale: pendiente",
          position: "pos: pendiente",
          debug: "debug: pendiente",
        });
        hostElement.replaceChildren();

        const [nextCoreStatus, nextModelStatus] = await Promise.all([
          checkAsset(CUBISM_CORE_PATH),
          checkAsset(resolvedModelPath),
        ]);

        if (cancelled) return;
        setCubismCoreStatus(nextCoreStatus);
        setModelAssetStatus(nextModelStatus);

        if (nextCoreStatus === "missing" || nextModelStatus === "missing") {
          throw new Error("Faltan recursos Live2D locales.");
        }

        setRenderStatus("loading");
        await loadScriptOnce(CUBISM_CORE_PATH, CUBISM_CORE_SCRIPT_ID);
        if (!window.Live2DCubismCore) {
          throw new Error("Cubism Core no quedo disponible en window.");
        }

        const [PIXI, engine] = await Promise.all([
          import("pixi.js"),
          import("untitled-pixi-live2d-engine/cubism") as Promise<Live2DEngineModule>,
        ]);

        if (!live2dPluginRegistered) {
          PIXI.extensions.add(engine.Live2DPlugin);
          live2dPluginRegistered = true;
        }
        engine.configureCubismSDK?.({ memorySizeMB: 32 });

        const app = new PIXI.Application();
        await app.init({
          backgroundAlpha: 0,
          antialias: true,
          autoDensity: true,
          preference: "webgl",
          resolution: window.devicePixelRatio || 1,
          resizeTo: hostElement,
        });
        app.stage.sortableChildren = true;

        if (cancelled) {
          app.destroy();
          return;
        }

        app.canvas.className = "live2d-canvas";
        hostElement.replaceChildren(app.canvas);
        appRef.current = app;
        setCanvasStatus(app.canvas.isConnected && app.canvas.width > 0 && app.canvas.height > 0 ? "ok" : "missing");

        const model = await engine.Live2DModel.from(resolvedModelPath, {
          autoInteract: false,
          autoUpdate: true,
          ticker: app.ticker,
        });

        if (cancelled) {
          model.destroy({ children: true, texture: false, baseTexture: false });
          return;
        }

        model.visible = true;
        model.alpha = 1;
        model.zIndex = 1;
        modelRef.current = model;
        app.stage.addChild(model);
        setModelLoaded(true);
        setModelVersion((current) => current + 1);
        await nextAnimationFrame();
        if (cancelled) return;

        let latestFit: FitResult | null = null;
        let loggedFit = false;
        const resize = () => {
          latestFit = applyModelPreset(model, hostElement.clientWidth, hostElement.clientHeight, LIVE2D_DEFAULT_PRESET);
          const canvas = app.canvas;
          const nextDiagnostics = {
            host: `host: ${hostElement.clientWidth}x${hostElement.clientHeight}`,
            canvas: `canvas: ${canvas.width}x${canvas.height}`,
            model: `modelo: ${Math.round(model.width)}x${Math.round(model.height)}`,
            bounds: `bounds: ${Math.round(latestFit.beforeBounds.width)}x${Math.round(latestFit.beforeBounds.height)} -> ${Math.round(latestFit.finalBounds.width)}x${Math.round(latestFit.finalBounds.height)}`,
            scale: `scale: ${latestFit.scale.toFixed(4)}`,
            position: `pos: ${Math.round(latestFit.x)},${Math.round(latestFit.y)}`,
            debug: `preset: ${LIVE2D_DEFAULT_PRESET} / debug: window.__airiLive2D`,
          };
          setDiagnostics(nextDiagnostics);
          if (import.meta.env.DEV && !loggedFit) {
            loggedFit = true;
            console.info("Live2D fit diagnostics", {
              hostWidth: hostElement.clientWidth,
              hostHeight: hostElement.clientHeight,
              canvasWidth: canvas.width,
              canvasHeight: canvas.height,
              preset: LIVE2D_DEFAULT_PRESET,
              beforeBounds: latestFit.beforeBounds,
              scale: latestFit.scale,
              afterBounds: latestFit.afterBounds,
              finalBounds: latestFit.finalBounds,
              position: { x: latestFit.x, y: latestFit.y },
            });
          }
        };

        resize();
        const clearTestSquare = () => {
          if (!testSquareRef.current) return;
          testSquareRef.current.destroy();
          testSquareRef.current = null;
        };
        const testSquare = () => {
          clearTestSquare();
          const square = createTestSquare(PIXI);
          testSquareRef.current = square;
          app.stage.addChild(square);
          app.render();
        };
        const dump = () => ({
          host: {
            width: hostElement.clientWidth,
            height: hostElement.clientHeight,
            rect: hostElement.getBoundingClientRect().toJSON?.() ?? hostElement.getBoundingClientRect(),
          },
          canvas: {
            connected: app.canvas.isConnected,
            width: app.canvas.width,
            height: app.canvas.height,
            cssWidth: app.canvas.style.width,
            cssHeight: app.canvas.style.height,
          },
          model: {
            loaded: true,
            x: model.x,
            y: model.y,
            width: model.width,
            height: model.height,
            alpha: model.alpha,
            visible: model.visible,
            scale: { x: model.scale.x, y: model.scale.y },
            bounds: getModelBounds(model),
          },
          stage: {
            children: app.stage.children.length,
            childTypes: app.stage.children.map((child) => child.constructor.name),
          },
          fit: latestFit,
          hasTestSquare: Boolean(testSquareRef.current),
        });
        const set = (next: { x?: number; y?: number; scale?: number; alpha?: number; visible?: boolean }) => {
          if (typeof next.x === "number") model.x = next.x;
          if (typeof next.y === "number") model.y = next.y;
          if (typeof next.scale === "number") model.scale.set(next.scale, next.scale);
          if (typeof next.alpha === "number") model.alpha = next.alpha;
          if (typeof next.visible === "boolean") model.visible = next.visible;
          app.render();
        };
        const fit = () => {
          latestFit = fitModelToHost(model, hostElement.clientWidth, hostElement.clientHeight);
          app.render();
        };
        const restoreModel = () => {
          resize();
          app.render();
        };

        if (import.meta.env.DEV) {
          window.__airiLive2D = {
            app,
            model,
            PIXI,
            host: hostElement,
            canvas: app.canvas,
            dump,
            set,
            fit,
            testSquare,
            clearTestSquare,
            restoreModel,
          };
          console.info("Airi Live2D debug exposed at window.__airiLive2D", window.__airiLive2D.dump());
        }

        const resizeObserver = new ResizeObserver(resize);
        resizeObserver.observe(hostElement);
        resizeObserverRef.current = resizeObserver;

        setRenderStatus("ready");
        setModelVersion((current) => current + 1);
      } catch (error) {
        const message = error instanceof Error ? error.message : "Error desconocido al cargar Live2D.";
        console.warn("Live2D avatar failed to load", message);
        if (!cancelled) {
          setRenderStatus("error");
          setCanvasStatus((current) => (current === "checking" ? "missing" : current));
          setErrorMessage(message);
          onLoadError?.();
        }
      }
    }

    void boot();

    return () => {
      cancelled = true;
      if (window.__airiLive2D?.host === hostElement) {
        delete window.__airiLive2D;
      }
      resizeObserverRef.current?.disconnect();
      resizeObserverRef.current = null;
      testSquareRef.current?.destroy();
      testSquareRef.current = null;
      modelRef.current?.destroy({ children: true, texture: false, baseTexture: false });
      modelRef.current = null;
      appRef.current?.destroy();
      appRef.current = null;
      hostElement.replaceChildren();
    };
  }, [onLoadError, resolvedModelPath]);

  const showDiagnostics = renderStatus === "error" || LIVE2D_DEBUG;

  return (
    <div className={`live2d-avatar avatar-${state} live2d-${renderStatus}`} aria-label="Avatar Live2D de Airi">
      <div className="live2d-canvas-host" ref={hostRef} />
      {showDiagnostics ? (
        <div className="live2d-diagnostic">
          <strong>{renderStatus === "error" ? "Live2D no pudo renderizar" : renderStatus === "ready" ? "Live2D listo" : "Cargando Live2D..."}</strong>
          <span>Cubism Core: {statusLabel(cubismCoreStatus)}</span>
          <span>Modelo: {statusLabel(modelAssetStatus)}</span>
          <span>Canvas: {statusLabel(canvasStatus)}</span>
          <span>Modelo cargado: {yesNo(modelLoaded)}</span>
          {LIVE2D_DEBUG ? <small>{diagnostics.host} / {diagnostics.canvas}</small> : null}
          {LIVE2D_DEBUG ? <small>{diagnostics.model} / {diagnostics.bounds}</small> : null}
          {LIVE2D_DEBUG ? <small>{diagnostics.scale} / {diagnostics.position}</small> : null}
          {LIVE2D_DEBUG ? <small>{diagnostics.debug}</small> : null}
          {errorMessage ? <small>{errorMessage}. Revisa que Cubism Core sea 5.x; Core 6 no es compatible con este runtime.</small> : null}
        </div>
      ) : null}
    </div>
  );
}
