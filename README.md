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

Create the Python environment from the repository root:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r services/api/requirements.txt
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
- `GEMINI_API_KEY`: optional Gemini key for real conversational runtime.
- `AIRI_AI_PROVIDER`, `AIRI_LOCAL_AI_PROVIDER`: provider por defecto y fallback local.
- `AIRI_OLLAMA_BASE_URL`, `AIRI_OLLAMA_MODEL`, `AIRI_OLLAMA_REASONING_MODEL`: configuración de Ollama local.
- `AIRI_GEMINI_FALLBACK_TO_LOCAL`, `AIRI_ENABLE_MOCK_FALLBACK`: políticas de fallback.
- `AIRI_TTS_PROVIDER`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL_ID`: configuración TTS; no guardar secretos en git.
- `AIRI_STT_MODEL`: modelo faster-whisper para pruebas (`tiny`, `base` o `small`).
- `AIRI_STT_PROCESS_ISOLATION=true`: ejecuta faster-whisper en un worker hijo persistente para proteger FastAPI de fallos nativos.
- `AIRI_STT_WORKER_TIMEOUT_SECONDS=90`: tiempo máximo de espera del worker.
- `AIRI_STT_PRELOAD=false`: deja el worker bajo demanda durante desarrollo.

En Windows, GSMTC requiere las proyecciones `winrt-Windows.Media.Control`, `winrt-Windows.Foundation` y `winrt-Windows.Foundation.Collections`. PyWinRT las distribuye por namespace; `Media.Control` por sí solo no instala necesariamente `Foundation`.
- `CODEX_CLI_PATH`, `CLAUDE_CODE_CLI_PATH`: reserved for future coding provider integrations.
- `AIRI_CODING_SANDBOX_ROOT`: future isolated workspace root for safe coding runs.

## Development

Run the local API from the repository root after creating the Python environment:

```bash
npm run dev:api
```

Run the web preview mode in Vite:

```bash
npm run dev:desktop
```

Run the desktop overlay mode with Tauri:

```bash
npm run desktop
```

During development, use two terminals:

```bash
# Terminal 1
npm run dev:api

# Terminal 2
npm run desktop
```

`npm run tauri:dev` remains available and is equivalent to the desktop command.

If port `5173` is occupied on Windows, find and stop the process:

```bat
netstat -ano | findstr :5173
taskkill /PID <PID> /F
```

If closing Tauri prints a Vite lifecycle message, it is not necessarily critical when the desktop window opened and ran correctly.


## Local Development Storage

In development, Airi uses local JSON storage by default.

- Storage mode: `AIRI_STORAGE_MODE=json`
- Local file: `services/api/data/airi-dev-store.json`
- The file is created automatically with seed areas and projects when the API starts.
- Areas, projects, conversations, messages, tasks, avatar states, and local memories are stored there in development.
- Local memory supports simple notes, ideas, preferences, project facts, decisions, and task context.
- There are no embeddings or semantic retrieval yet; Airi only sends up to 3 recent relevant memories by area/project.
- This JSON store is only for local development and is ignored by git.
- Supabase Postgres remains the intended future storage backend.
- To reset local development data, stop the API and delete `services/api/data/airi-dev-store.json`; it will be recreated from seed on next API start.

## Gemini Runtime
Airi can use Gemini for conversational responses through the current `google-genai` SDK, with mock fallback.

Configuration lives in `.env` or process environment:

- `AIRI_AI_PROVIDER=mock`: default local mock mode.
- `AIRI_AI_PROVIDER=gemini`: auto mode prefers Gemini when `GEMINI_API_KEY` is available.
- `GEMINI_API_KEY`: your Gemini API key. Never commit `.env`.
- `GEMINI_MODEL=gemini-2.5-flash`: default model used when no model is provided.

The desktop provider selector supports Auto, Gemini, and Mock. Codex and Claude are visible as future options only; they are not connected yet.

If Gemini fails or no key is available for an explicit Gemini request, Airi falls back to mock and returns `provider_used=mock_fallback`.

## Desktop UI Direction

Airi's primary UI is optimized for a compact overlay-style desktop window. The full dashboard is planned as a future secondary view, not the default experience.
## API Endpoints

- `GET /health`
- `GET /areas`
- `POST /areas`
- `GET /projects`
- `POST /projects`
- `POST /chat`
- `POST /chat/mock`
- `GET /memories`
- `POST /memories`
- `DELETE /memories/{memory_id}`
- `POST /agent/intent/mock`
- `POST /coding/run/mock`

## Current Boundaries

- Gemini and Ollama are connected as conversational providers; Codex CLI and Claude Code remain future adapters.
- Coding provider adapters are still mocks and interfaces only.
- No real code edits are executed.
- Sensitive actions must be modeled as approvals before future execution.

## Current Capabilities

Airi es un asistente personal desktop local-first con conversación, memoria global y contextual, acciones locales seguras, búsquedas, tray, Modo juego, PTT con Bloq Despl, voz en segundo plano, confirmaciones habladas y controles multimedia de Windows.

La arquitectura principal separa desktop, API FastAPI, chat runtime, action router, adapters, storage, STT y TTS. En Modo juego el flujo es:

```txt
Bloq Despl -> grabación -> STT -> validación -> normalización -> routing

La carga de faster-whisper está aislada del proceso FastAPI. Consulta
[`docs/stt.md`](docs/stt.md) para el diagnóstico independiente y los estados
de error controlados.

El routing de acciones usa reglas determinísticas como fast path y un
clasificador semántico local de Ollama para frases no resueltas. El modelo solo
devuelve intención JSON; nunca ejecuta acciones directamente. Consulta
[`docs/model-routing.md`](docs/model-routing.md).
-> confirmación si corresponde -> adaptador seguro -> TTS
```

Las acciones usan una whitelist cerrada, no usan `shell=True` ni `eval`, rechazan URLs y rutas arbitrarias, y no aceptan `action_id` inventados por el LLM. Las acciones que cambian el foco requieren confirmación. Los controles multimedia no cambian el foco y las respuestas no afirman acciones no ejecutadas.

Los comandos genéricos como `sube el volumen` controlan el volumen de Windows. El volumen interno de Spotify, una canción o un reproductor todavía no está conectado y requiere una futura integración con OAuth/Spotify Web API. Frases ambiguas como `sube la música` o `baja la música` piden aclaración y no ejecutan nada. `pon Spotify al 50 por ciento` nunca significa abrir Spotify. Tampoco están implementados porcentajes exactos, wake word, selección de canción concreta ni Android voice-only.

Consulta [docs/command-routing.md](docs/command-routing.md) para la matriz de normalización, routing y volumen.

## Development Dependencies

Las dependencias de desarrollo de Python están en `requirements-dev.txt`:

```bash
python -m pip install -r requirements-dev.txt
```

La suite se ejecuta con:

```bash
python -m pytest services/api/tests -q
python -m compileall services/api/app
```

## Multimedia en Windows

Play, pause, siguiente, anterior y stop intentan usar GSMTC para seleccionar y verificar una sesión multimedia. WM_APPCOMMAND queda como fallback controlado para órdenes genéricas; si no se puede verificar el estado, Airi responde como `sent_unconfirmed` y no afirma éxito. El volumen de Windows sigue usando WM_APPCOMMAND. El volumen interno de Spotify todavía no está implementado.

Consulta [docs/media-control.md](docs/media-control.md) y usa la utilidad de diagnóstico para listar sesiones sin ejecutar controles.

## Technical Debt

- `npm audit` currently reports Vite/esbuild vulnerabilities whose suggested fix upgrades Vite to a new major version, so that is deferred until the desktop toolchain is ready for that upgrade.

See `docs/` for architecture, memory, safety, coding orchestrator, and avatar state notes.









