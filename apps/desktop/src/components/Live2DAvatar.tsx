import { useEffect, useMemo, useState } from "react";
import type { OverlayAvatarState } from "../types/avatar";

export const DEFAULT_LIVE2D_MODEL_PATH = "haru_greeter_t05.model3.json";

const LIVE2D_MODEL_BASE_PATH = "/live2d/airi-generic/";
const CUBISM_CORE_PATH = "/live2d/live2dcubismcore.min.js";

type Live2DAvatarProps = {
  state: OverlayAvatarState;
  modelPath?: string;
  onLoadError?: () => void;
};

type AssetStatus = "checking" | "ok" | "missing";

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
    // Some dev servers or static targets may not support HEAD consistently.
  }

  try {
    const response = await fetch(path, { method: "GET", cache: "no-store" });
    return response.ok ? "ok" : "missing";
  } catch {
    return "missing";
  }
}

function statusLabel(status: AssetStatus): string {
  if (status === "checking") return "revisando";
  return status === "ok" ? "ok" : "falta";
}

export function Live2DAvatar({
  state,
  modelPath = DEFAULT_LIVE2D_MODEL_PATH,
  onLoadError,
}: Live2DAvatarProps) {
  const [cubismCoreStatus, setCubismCoreStatus] = useState<AssetStatus>("checking");
  const [modelStatus, setModelStatus] = useState<AssetStatus>("checking");
  const resolvedModelPath = useMemo(() => resolveModelPath(modelPath), [modelPath]);

  useEffect(() => {
    let cancelled = false;

    setCubismCoreStatus("checking");
    setModelStatus("checking");

    async function checkAssets() {
      const [nextCoreStatus, nextModelStatus] = await Promise.all([
        checkAsset(CUBISM_CORE_PATH),
        checkAsset(resolvedModelPath),
      ]);

      if (cancelled) return;
      setCubismCoreStatus(nextCoreStatus);
      setModelStatus(nextModelStatus);

      if (nextCoreStatus === "missing" || nextModelStatus === "missing") {
        onLoadError?.();
      }
    }

    void checkAssets();

    return () => {
      cancelled = true;
    };
  }, [onLoadError, resolvedModelPath]);

  return (
    <div className={`live2d-avatar avatar-${state}`} aria-label="Diagnostico Live2D">
      <div className="live2d-diagnostic">
        <strong>Live2D engine pendiente</strong>
        <span>Cubism Core: {statusLabel(cubismCoreStatus)}</span>
        <span>Modelo: {statusLabel(modelStatus)}</span>
      </div>
    </div>
  );
}
