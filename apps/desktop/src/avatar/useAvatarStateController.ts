import { useCallback, useEffect, useRef } from "react";
import type { MutableRefObject } from "react";
import { getAvatarStateDefinition } from "./avatarStates";
import type { OverlayAvatarState } from "../types/avatar";

type MaybeRecord = Record<string, unknown>;

type AvatarMotionModel = {
  motion?: (group: string, index?: number, priority?: unknown) => unknown;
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

function collectMotionGroups(model: AvatarMotionModel): Set<string> {
  const groups = new Set<string>();
  const internalModel = asRecord(model.internalModel);
  const settings = asRecord(internalModel?.settings) ?? asRecord(internalModel?.modelSetting);
  const json = asRecord(settings?.json);
  const fileReferences = asRecord(json?.FileReferences) ?? asRecord(json?.fileReferences);
  const motions = asRecord(settings?.motions) ?? asRecord(fileReferences?.Motions) ?? asRecord(fileReferences?.motions);

  if (motions) {
    Object.keys(motions).forEach((group) => groups.add(group));
  }

  return groups;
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

function playFirstAvailableMotion(model: AvatarMotionModel, candidates: string[]): string | null {
  if (typeof model.motion !== "function") return null;

  const availableGroups = collectMotionGroups(model);
  const motionGroup = candidates.find((candidate) => availableGroups.size === 0 || availableGroups.has(candidate));
  if (!motionGroup) return null;

  try {
    model.motion(motionGroup, 0);
    return motionGroup;
  } catch (error) {
    console.debug("Airi avatar motion unavailable", { motionGroup, error });
    return null;
  }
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
    console.debug("Airi avatar expression unavailable", { expression, error });
    return null;
  }
}

export function useAvatarStateController<TModel extends AvatarMotionModel>({
  state,
  modelRef,
  enabled,
  version = 0,
}: AvatarStateControllerOptions<TModel>) {
  const previousStateRef = useRef<OverlayAvatarState | null>(null);

  const applyState = useCallback((nextState: OverlayAvatarState, force = false) => {
    const model = modelRef.current;
    if (!enabled || !model) return null;
    if (!force && previousStateRef.current === nextState) return null;

    previousStateRef.current = nextState;
    const definition = getAvatarStateDefinition(nextState);
    const motion = playFirstAvailableMotion(model, definition.motionGroups);
    const expression = applyFirstAvailableExpression(model, definition.expressions);

    return { state: nextState, motion, expression };
  }, [enabled, modelRef]);

  useEffect(() => {
    applyState(state);
  }, [applyState, state, version]);

  return { applyState };
}
