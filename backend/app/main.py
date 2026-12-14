"""ModelBench FastAPI application."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import get_settings
from .deps import get_db
from .routers import runs, suites, system


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_db().init_schema()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ModelBench API",
        version=__version__,
        description="Reproducible local LLM evaluation over Ollama. Local-only.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(system.router, prefix="/api")
    app.include_router(suites.router, prefix="/api")
    app.include_router(runs.router, prefix="/api")
    return app


app = create_app()
