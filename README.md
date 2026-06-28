# Airi

Airi is a local-first desktop foundation for a personal AI system with memory, life areas, projects, an emotional 2D avatar, and a safe coding mode.

This first version is intentionally minimal: it creates the monorepo shape, a functional FastAPI mock backend, a Tauri + React desktop shell, Supabase migrations, shared types, prompt seeds, and safety documentation.

## Stack

- Monorepo with npm workspaces.
- Desktop app: Tauri + React + TypeScript + Vite.
- Local API: Python + FastAPI.
- Database target: Supabase Postgres.
- AI provider architecture prepared for Gemini, Codex CLI, and Claude Code through adapters and mocks.

## Repository

The clean repository root is `airi/`.

```txt
airi/
|-- apps/
|   `-- desktop/
|-- services/
|   `-- api/
|-- packages/
|   |-- shared-types/
|   |-- prompts/
|   |-- tool-schemas/
|   `-- security-rules/
|-- supabase/
|   |-- migrations/
|   `-- seed/
|-- docs/
|-- .env.example
|-- README.md
`-- package.json
```

## Install

Requirements:

- Node.js 20+
- Python 3.11+
- Rust toolchain for Tauri
- Supabase CLI when applying migrations locally

Install JavaScript dependencies:

```bash
npm install
```

Create the Python environment:

```bash
cd services/api
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy environment defaults from the repository root:

```bash
copy .env.example .env
```

## Environment

- `AIRI_API_HOST`: local API host, defaults to `127.0.0.1`.
- `AIRI_API_PORT`: local API port, defaults to `8787`.
- `AIRI_API_BASE_URL`: desktop-to-API URL.
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`: reserved for future Supabase integration.
- `GEMINI_API_KEY`: reserved for future Gemini integration.
- `CODEX_CLI_PATH`, `CLAUDE_CODE_CLI_PATH`: reserved for future coding provider integrations.
- `AIRI_CODING_SANDBOX_ROOT`: future isolated workspace root for safe coding runs.

## Development

Run the API from the repository root after creating the local Python environment:

```bash
npm run dev:api
```

Run the desktop web shell:

```bash
npm run dev:desktop
```

Default development entrypoint, currently equivalent to the desktop web shell:

```bash
npm run dev
```

Run Tauri desktop:

```bash
npm run tauri:dev
```

## API Endpoints

- `GET /health`
- `GET /areas`
- `POST /areas`
- `GET /projects`
- `POST /projects`
- `POST /chat/mock`
- `POST /agent/intent/mock`
- `POST /coding/run/mock`

## Current Boundaries

- Gemini, Codex CLI, and Claude Code are not connected yet.
- Provider adapters are mocks and interfaces only.
- No real code edits are executed.
- Sensitive actions must be modeled as approvals before future execution.

## Technical Debt

- `npm audit` currently reports 2 Vite/esbuild-related vulnerabilities. npm's suggested fix upgrades Vite to a new major version, so it is deferred until the desktop toolchain is ready for that upgrade.

See `docs/` for architecture, memory, safety, coding orchestrator, and avatar state notes.

