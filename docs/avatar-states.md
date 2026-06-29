# Avatar States

Airi's avatar exposes emotional and operational state without becoming the source of truth.

## States

- `idle`: available, no active input.
- `listening`: user is typing or speaking.
- `thinking`: runtime is processing.
- `planning`: Airi is preparing steps or deciding how to act.
- `coding`: a coding provider is preparing or executing approved work.
- `reviewing`: Airi is inspecting results, diffs, or logs.
- `warning`: a risky or blocked action needs attention.
- `success`: an action completed successfully.
- `error`: an action failed.
- `overload`: context, tools, or user requests exceed safe limits.


## Frontend State Controller

The desktop app currently supports these interactive avatar states in the compact overlay:

- `idle`: soft breathing animation.
- `thinking`: warmer pulse/glow while Airi is processing.
- `success`: teal success glow after a good response or saved action.
- `error`: soft red warning border after API/runtime failures.
- `listening`: blue glow/attention pulse for input/listening flows.
- `coding`: subtle scanline/code focus effect for future coding mode.
- `warning`: yellow caution glow for risky or blocked actions.

`useAvatarStateController` applies the state to the Live2D model when `Live2DAvatar.state` changes. It tries available motions and expressions defensively; if the selected model does not expose a matching motion or expression, Airi falls back to CSS-only feedback.

In development, expand the context panel and use `Probar avatar` to force `idle`, `thinking`, `success`, `error`, `listening`, `coding`, or `warning` without calling the backend.

Motions and expressions depend on the active Live2D model. Future model swaps should update `apps/desktop/src/avatar/avatarStates.ts` with the model's real motion groups and expression names.

## Live2D Runtime

The desktop UI renders the current Live2D model with PixiJS v8 and `untitled-pixi-live2d-engine`.

- Default model folder: `apps/desktop/public/live2d/airi-generic/`
- Default model file: `haru_greeter_t05.model3.json`
- Default public URL: `/live2d/airi-generic/haru_greeter_t05.model3.json`
- Cubism Core path: `apps/desktop/public/live2d/live2dcubismcore.min.js`

Keep `live2dcubismcore.min.js` on a Cubism SDK 5.x build for this runtime. Cubism Core 6 did not render correctly with the current PixiJS v8 + `untitled-pixi-live2d-engine` integration.

`Live2DAvatar` supports three placement presets: `full`, `portrait`, and `face`. The default is `portrait` for the compact 360x560 overlay. Runtime diagnostics are hidden by default; set `LIVE2D_DEBUG = true` in `Live2DAvatar.tsx` when debugging placement or asset loading.

In development, `window.__airiLive2D` exposes manual tools: `dump()`, `set()`, `fit()`, `testSquare()`, `clearTestSquare()`, and `restoreModel()`.

To prepare a replacement model, add the new model folder under `apps/desktop/public/live2d/`, then pass a new `modelPath` to `Live2DAvatar` or update the default path constant. Keep model textures, motions, physics, pose, and `.moc3` files together with the `.model3.json` paths intact.

Use only models that are original, purchased, or clearly licensed for your use. Do not commit or redistribute Live2D models when their license does not allow it.

TODO: Add transition rules, motion mapping, and expression names once the final avatar model is chosen.


