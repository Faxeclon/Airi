import { useCallback, useEffect, useRef } from "react";
import type { MutableRefObject } from "react";
import { getAvatarStateDefinition } from "./avatarStates";
import type { OverlayAvatarState } from "../types/avatar";

type MaybeRecord = Record<string, unknown>;

type AvatarMotionModel = {
  motion?: (group: string, index?: number, priority?: number) => Promise<boolean> | boolean;
  parallelMotion?: (group: string, index?: number, priority?: number) => Promise<boolean> | boolean;
  stopMotions?: () => void;
  expression?: (nameOrIndex?: string | number) => unknown;
  internalModel?: unknown;
};

type AvatarStateControllerOptions<TModel extends AvatarMotionModel> = {
  state: OverlayAvatarState;
  modelRef: MutableRefObject<TModel | null>;
  enabled: boolean;
  version?: number;
};

function asRecord(value: unknown): MaybeRecord | null {
  return value && typeof value === "object" ? value as MaybeRecord : null;
}

function wait(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function collectExpressions(model: AvatarMotionModel): Set<string> {
  const expressions = new Set<string>();
  const internalModel = asRecord(model.internalModel);
  const settings = asRecord(internalModel?.settings) ?? asRecord(internalModel?.modelSetting);
  const json = asRecord(settings?.json);
  const fileReferences = asRecord(json?.FileReferences) ?? asRecord(json?.fileReferences);
  const rawExpressions = settings?.expressions ?? fileReferences?.Expressions ?? fileReferences?.expressions;

  if (Array.isArray(rawExpressions)) {
    rawExpressions.forEach((expression) => {
      const record = asRecord(expression);
      const name = record?.Name ?? record?.name;
      if (typeof name === "string") expressions.add(name);
    });
  }

  return expressions;
}

function applyFirstAvailableExpression(model: AvatarMotionModel, candidates: string[]): string | null {
  if (typeof model.expression !== "function") return null;

  const availableExpressions = collectExpressions(model);
  const expression = candidates.find((candidate) => availableExpressions.size === 0 || availableExpressions.has(candidate));

  if (!expression) return null;

  try {
    model.expression(expression);
    return expression;
  } catch (error) {
    if (import.meta.env.DEV) {
      console.debug("Airi avatar expression unavailable", { expression, error });
    }

    return null;
  }
}

async function playStateMotion(
  model: AvatarMotionModel,
  state: OverlayAvatarState,
): Promise<{ motion: string | null; ok: boolean | null }> {
  const definition = getAvatarStateDefinition(state);
  const config = definition.motion;

  if (typeof model.motion !== "function") {
    return { motion: null, ok: null };
  }

  try {
    if (config.stopBeforePlay) {
      model.stopMotions?.();

      if (config.delayAfterStopMs > 0) {
        await wait(config.delayAfterStopMs);
      }
    }

    const ok = await model.motion(config.group, config.index, config.priority);
    const motion = `${config.group || "<default>"}:${config.index}`;

    if (import.meta.env.DEV) {
      console.info("[Airi Avatar] motion", {
        state,
        motion,
        priority: config.priority,
        ok,
      });
    }

    return { motion, ok };
  } catch (error) {
    if (import.meta.env.DEV) {
      console.warn("[Airi Avatar] motion failed", {
        state,
        group: config.group,
        index: config.index,
        priority: config.priority,
        error,
      });
    }

    return { motion: null, ok: false };
  }
}

export function useAvatarStateController<TModel extends AvatarMotionModel>({
  state,
  modelRef,
  enabled,
  version = 0,
}: AvatarStateControllerOptions<TModel>) {
  const previousStateRef = useRef<OverlayAvatarState | null>(null);
  const runIdRef = useRef(0);

  const applyState = useCallback(async (nextState: OverlayAvatarState, force = false) => {
    const model = modelRef.current;

    if (!enabled || !model) return null;
    if (!force && previousStateRef.current === nextState) return null;

    previousStateRef.current = nextState;

    const currentRunId = runIdRef.current + 1;
    runIdRef.current = currentRunId;

    const definition = getAvatarStateDefinition(nextState);
    const motionResult = await playStateMotion(model, nextState);

    if (runIdRef.current !== currentRunId) return null;

    const expression = applyFirstAvailableExpression(model, definition.expressions);

    return {
      state: nextState,
      motion: motionResult.motion,
      motionOk: motionResult.ok,
      expression,
    };
  }, [enabled, modelRef]);

  useEffect(() => {
    void applyState(state);
  }, [applyState, state, version]);

  return { applyState };
}