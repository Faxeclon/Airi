from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.api.app.routers import agent, areas, chat, coding, memories, projects, providers, stt, tts
from services.api.app.services.stt_worker_manager import shutdown_stt_worker_manager

app = FastAPI(title="Airi API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
def shutdown_workers() -> None:
    shutdown_stt_worker_manager()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "airi-api"}


app.include_router(areas.router)
app.include_router(projects.router)
app.include_router(chat.router)
app.include_router(agent.router)
app.include_router(coding.router)
app.include_router(memories.router)
app.include_router(providers.router)
app.include_router(tts.router)
app.include_router(stt.router)
