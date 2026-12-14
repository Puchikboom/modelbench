"""System endpoints: health, servers, models."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from .. import __version__
from ..config import Settings
from ..deps import get_ollama, get_settings, ollama_for
from ..ollama import OllamaClient, OllamaError
from ..schemas import HealthOut, ServerInfo

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthOut)
async def health(
    settings: Settings = Depends(get_settings),
    ollama: OllamaClient = Depends(get_ollama),
) -> HealthOut:
    reachable = await ollama.is_reachable()
    count = 0
    if reachable:
        try:
            count = len(await ollama.list_models())
        except OllamaError:
            reachable = False
    return HealthOut(
        status="ok" if reachable else "degraded",
        version=__version__,
        ollama_reachable=reachable,
        models_count=count,
    )


@router.get("/servers", response_model=list[ServerInfo])
async def servers(settings: Settings = Depends(get_settings)) -> list[ServerInfo]:
    out: list[ServerInfo] = []
    for entry in settings.servers():
        client = ollama_for(entry["url"])
        reachable = await client.is_reachable()
        version = await client.version() if reachable else None
        count = 0
        if reachable:
            try:
                count = len(await client.list_models())
            except OllamaError:
                count = 0
        out.append(
            ServerInfo(
                name=entry["name"], url=entry["url"], kind=entry["kind"],
                reachable=reachable, version=version, models_count=count,
            )
        )
    return out


@router.get("/models")
async def models(server: str | None = Query(None)) -> list[dict]:
    client = ollama_for(server)
    try:
        raw = await client.list_models()
    except OllamaError:
        return []
    return [
        {
            "name": m.get("name") or m.get("model"),
            "size": m.get("size", 0),
            "parameter_size": (m.get("details") or {}).get("parameter_size"),
            "quantization": (m.get("details") or {}).get("quantization_level"),
        }
        for m in raw
    ]
