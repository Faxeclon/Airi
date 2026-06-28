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

TODO: Add transition rules, animation names, and UI event mapping.
