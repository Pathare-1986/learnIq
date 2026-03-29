import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.error_handlers import register_exception_handlers
from src.db.mongo import MongoDB
from src.routes.ai_twin_routes import router as ai_twin_router
from src.routes.auth_routes import router as auth_router
from src.routes.cognitive_routes import router as cognitive_router
from src.routes.interaction_routes import router as interaction_router
from src.routes.knowledge_graph_routes import router as knowledge_graph_router
from src.routes.relearn_routes import router as relearn_router
from src.routes.root_cause_routes import router as root_cause_router
from src.routes.study_timeline_routes import router as study_timeline_router
from src.routes.workflow_routes import router as workflow_router
from src.services.ai_twin_service import ensure_default_twin_profile


def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue

        os.environ.setdefault(key, value.strip())


_load_env_file()

app = FastAPI(title="Auth API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)


@app.on_event("startup")
async def on_startup() -> None:
    await MongoDB.connect()
    await ensure_default_twin_profile()


@app.on_event("shutdown")
async def on_shutdown() -> None:
    await MongoDB.close()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(ai_twin_router)
app.include_router(root_cause_router)
app.include_router(relearn_router)
app.include_router(cognitive_router)
app.include_router(interaction_router)
app.include_router(knowledge_graph_router)
app.include_router(workflow_router)
app.include_router(study_timeline_router)
