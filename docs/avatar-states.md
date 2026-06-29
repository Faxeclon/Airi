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

## Live2D Development Model

The desktop UI currently exposes a `Live2DAvatar` diagnostic panel while the compatible PixiJS v8 Live2D engine is pending.

- Default model folder: `apps/desktop/public/live2d/airi-generic/`
- Default model file: `haru_greeter_t05.model3.json`
- Default public URL: `/live2d/airi-generic/haru_greeter_t05.model3.json`

To prepare a replacement model, add the new model folder under `apps/desktop/public/live2d/`, then pass a new `modelPath` to `Live2DAvatar` or update the default path constant. Keep model textures, motions, physics, pose, and `.moc3` files together with the `.model3.json` paths intact. Rendering will be wired once a compatible engine is selected.

Use only models that are original, purchased, or clearly licensed for your use. Do not commit or redistribute Live2D models when their license does not allow it.

For Cubism 3/4 models, the diagnostic checks whether `apps/desktop/public/live2d/live2dcubismcore.min.js` and the model JSON exist. It does not render Live2D yet.

TODO: Add transition rules, motion mapping, and expression names once the final avatar model is chosen.


