"""Fixtures: a fake Ollama client injected into the runner, fully offline."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import deps, runner
from app.config import get_settings
from app.main import create_app
from app.ollama import OllamaError, StreamChunk

_ORIG_GET_DB = deps.get_db
_ORIG_GET_OLLAMA = deps.get_ollama


class FakeOllama:
    """Deterministic stand-in for OllamaClient (async API)."""

    # A canned answer that satisfies most checks of the 'core' suite.
    ANSWER = (
        "```python\ndef is_prime(n):\n    return True\n```\n"
        "Red\nBlue\nYellow\n"
        "Una base de datos relacional es ... el la los que es una con para.\n"
        "A relational database is the data of and to with a.\n"
        '{"name": "Ana", "age": 30}\n391'
    )

    def __init__(
        self, settings=None, base_url=None, reachable: bool = True, answer: str | None = None
    ):
        self._reachable = reachable
        self._answer = answer if answer is not None else self.ANSWER
        self.unloaded: list[str] = []

    async def is_reachable(self) -> bool:
        return self._reachable

    async def version(self) -> str | None:
        return "9.9.9" if self._reachable else None

    async def list_models(self) -> list[dict]:
        return [
            {"name": "fake:3b", "size": 2_000_000_000,
             "details": {"parameter_size": "3B", "quantization_level": "Q4_K_M"}}
        ]

    async def running_models(self) -> list[dict]:
        return [{"name": "fake:3b", "size_vram": 2_500_000_000}]

    async def unload(self, model: str) -> None:
        self.unloaded.append(model)

    async def chat(
        self, model, messages, options=None, *, think=None, keep_alive="2m"
    ) -> StreamChunk:
        return StreamChunk(
            content=self._answer,
            done=True,
            total_duration_ns=1_000_000_000,
            eval_count=42,
            eval_duration_ns=500_000_000,
            prompt_eval_count=10,
        )


class FailingOllama(FakeOllama):
    async def chat(self, model, messages, options=None, *, think=None, keep_alive="2m"):
        raise OllamaError("modelo no disponible")


@pytest.fixture
def app_env(tmp_path, monkeypatch):
    monkeypatch.setenv("MODELBENCH_DB_PATH", str(tmp_path / "test.db"))
    get_settings.cache_clear()
    _ORIG_GET_DB.cache_clear()
    _ORIG_GET_OLLAMA.cache_clear()
    yield
    get_settings.cache_clear()
    _ORIG_GET_DB.cache_clear()
    _ORIG_GET_OLLAMA.cache_clear()


def make_client(monkeypatch, fake) -> TestClient:
    app = create_app()
    app.dependency_overrides[deps.get_ollama] = lambda: fake
    monkeypatch.setattr(deps, "get_ollama", lambda: fake)
    monkeypatch.setattr(runner, "OllamaClient", lambda settings, base_url=None: fake)
    return TestClient(app)


@pytest.fixture
def client(app_env, monkeypatch):
    with make_client(monkeypatch, FakeOllama()) as c:
        yield c
