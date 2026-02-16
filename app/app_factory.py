from __future__ import annotations

from fastapi import FastAPI

from app.api.routes.chat import router as chat_router
from app.api.routes.decide import router as decide_router
from app.api.routes.execution import router as execution_router
from app.api.routes.health import router as health_router
from app.api.routes.speech import router as speech_router
from app.core.logging_config import configure_logging
from app.core.settings import Settings


def create_app() -> FastAPI:
    settings = Settings.from_env()
    configure_logging(settings)
    app = FastAPI(title="Jarvis API", version="0.1.0")
    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(decide_router)
    app.include_router(execution_router)
    app.include_router(speech_router)
    return app
