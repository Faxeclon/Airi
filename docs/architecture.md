# Architecture

Airi is a local desktop app backed by a local API and Supabase Postgres.

## Boundaries

- `apps/desktop`: Tauri shell, React UI, TypeScript state and client calls.
- `services/api`: local FastAPI process, provider orchestration, safety checks, and database access.
- `packages/shared-types`: shared TypeScript contracts for UI and future clients.
- `packages/prompts`: versioned prompt seeds.
- `packages/tool-schemas`: tool declarations used by runtime and UI.
- `packages/security-rules`: shared safety constants for future validation.
- `supabase`: SQL migrations and seeds.

## Runtime Flow

1. Desktop sends user input to the local API.
2. API classifies intent before taking action.
3. API retrieves only relevant memory.
4. API routes conversational work to a runtime provider such as Gemini.
5. API routes coding work through the coding orchestrator and approval system.

TODO: Add persistence repositories, Supabase client wiring, and background worker boundaries.
## Desktop UI Direction

The primary Airi interface is oriented around a compact overlay mode: a small 2D avatar, quick text/audio input, and an expandable context panel for area, project, provider mode, and secondary options. A full dashboard should be treated as a future secondary view, not the default experience.
