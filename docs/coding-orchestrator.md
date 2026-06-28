# Coding Orchestrator

The coding orchestrator prepares future integrations with Codex CLI and Claude Code.

## Providers

- `CodexCodingProvider`: mock adapter for Codex CLI.
- `ClaudeCodingProvider`: mock adapter for Claude Code.

## Contract

Coding providers must support:

- `code_edit`
- `run_commands`
- `read_repo`

They also inherit common AI capabilities:

- `chat`
- `classify_intent`
- `summarize`

## Safety Flow

1. Classify the user intent.
2. Create an isolated workspace.
3. Produce a plan and command preview.
4. Request user approval.
5. Execute only approved actions.
6. Log tool calls, code runs, and approvals.

TODO: Add real workspace creation, diff previews, provider process management, and rollback handling.
