"""Shared dependencies."""

from __future__ import annotations

from functools import lru_cache

from .config import get_settings
from .db import Database
from .ollama import OllamaClient
from .repository import RunRepository


@lru_cache
def get_db() -> Database:
    db = Database(get_settings().db_path)
    db.init_schema()
    return db


@lru_cache
def get_ollama() -> OllamaClient:
    return OllamaClient(get_settings())


def ollama_for(server_url: str | None) -> OllamaClient:
    settings = get_settings()
    if not server_url or server_url.rstrip("/") == settings.ollama_url.rstrip("/"):
        return get_ollama()
    return OllamaClient(settings, base_url=server_url)


def get_runs() -> RunRepository:
    return RunRepository(get_db())
