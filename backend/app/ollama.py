"""Async Ollama client (chat, tags, ps, unload, version)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx

from .config import Settings


class OllamaError(RuntimeError):
    pass


@dataclass
class StreamChunk:
    content: str = ""
    thinking: str = ""
    done: bool = False
    total_duration_ns: int | None = None
    eval_count: int | None = None
    eval_duration_ns: int | None = None
    prompt_eval_count: int | None = None


class OllamaClient:
    def __init__(self, settings: Settings, base_url: str | None = None) -> None:
        self.settings = settings
        self.base_url = (base_url or settings.ollama_url).rstrip("/")

    def _client(self, timeout: float) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout, connect=self.settings.ollama_connect_timeout),
        )

    async def is_reachable(self) -> bool:
        try:
            async with self._client(3.0) as c:
                return (await c.get("/api/tags")).status_code == 200
        except httpx.HTTPError:
            return False

    async def version(self) -> str | None:
        try:
            async with self._client(3.0) as c:
                r = await c.get("/api/version")
                if r.status_code == 200:
                    return r.json().get("version")
        except httpx.HTTPError:
            return None
        return None

    async def list_models(self) -> list[dict]:
        try:
            async with self._client(10.0) as c:
                r = await c.get("/api/tags")
                r.raise_for_status()
                return r.json().get("models", [])
        except httpx.HTTPError as exc:
            raise OllamaError(f"No se pudo consultar Ollama: {exc}") from exc

    async def running_models(self) -> list[dict]:
        try:
            async with self._client(5.0) as c:
                r = await c.get("/api/ps")
                r.raise_for_status()
                return r.json().get("models", [])
        except httpx.HTTPError:
            return []

    async def unload(self, model: str) -> None:
        try:
            async with self._client(10.0) as c:
                await c.post("/api/generate", json={"model": model, "keep_alive": 0, "prompt": ""})
        except httpx.HTTPError:
            pass

    async def chat(
        self,
        model: str,
        messages: list[dict],
        options: dict | None = None,
        *,
        think: bool | None = None,
        keep_alive: str = "2m",
    ) -> StreamChunk:
        """Non-streaming chat; returns the final chunk with metrics."""
        payload: dict = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": options or {},
            "keep_alive": keep_alive,
        }
        if think is not None:
            payload["think"] = think
        try:
            async with self._client(self.settings.ollama_timeout) as c:
                r = await c.post("/api/chat", json=payload)
                if r.status_code >= 400:
                    raise OllamaError(f"Ollama {r.status_code}: {r.text[:300]}")
                data = r.json()
                if "error" in data:
                    raise OllamaError(str(data["error"]))
                msg = data.get("message") or {}
                return StreamChunk(
                    content=msg.get("content", ""),
                    thinking=msg.get("thinking", "") or "",
                    done=True,
                    total_duration_ns=data.get("total_duration"),
                    eval_count=data.get("eval_count"),
                    eval_duration_ns=data.get("eval_duration"),
                    prompt_eval_count=data.get("prompt_eval_count"),
                )
        except httpx.HTTPError as exc:
            raise OllamaError(f"Error de conexión con Ollama: {exc}") from exc

    async def chat_stream(
        self, model: str, messages: list[dict], options: dict | None = None, *, think=None
    ) -> AsyncIterator[StreamChunk]:
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": options or {},
            "keep_alive": "2m",
        }
        if think is not None:
            payload["think"] = think
        try:
            async with self._client(self.settings.ollama_timeout) as c:
                async with c.stream("POST", "/api/chat", json=payload) as resp:
                    if resp.status_code >= 400:
                        body = await resp.aread()
                        raise OllamaError(f"Ollama {resp.status_code}: {body.decode()[:300]}")
                    async for line in resp.aiter_lines():
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        if "error" in data:
                            raise OllamaError(str(data["error"]))
                        msg = data.get("message") or {}
                        yield StreamChunk(
                            content=msg.get("content", ""),
                            thinking=msg.get("thinking", "") or "",
                            done=bool(data.get("done", False)),
                            total_duration_ns=data.get("total_duration"),
                            eval_count=data.get("eval_count"),
                            eval_duration_ns=data.get("eval_duration"),
                            prompt_eval_count=data.get("prompt_eval_count"),
                        )
        except httpx.HTTPError as exc:
            raise OllamaError(f"Error de conexión con Ollama: {exc}") from exc
