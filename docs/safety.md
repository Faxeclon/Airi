# Safety

Airi starts with strict coding and action boundaries.

## Rules

- The agent must not touch real user files directly.
- Future code edits must happen in a temporary folder, temporary branch, or worktree.
- Destructive commands are not allowed.
- `.env` files and secret material must not be read or edited.
- `git push`, deploys, package publishes, and remote mutations are forbidden by default.
- Sensitive actions must be recorded in `approvals`.
- The user must approve before real changes are executed.

## Approval Model

The API should create approval records for sensitive actions before executing them. Execution should only continue when the approval status is `approved`.

TODO: Implement policy validation middleware and command/path scanners.
