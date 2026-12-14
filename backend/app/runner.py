"""Sequential evaluation runner.

Runs every task of a suite against each model in turn, unloading between models
so it works on low-VRAM machines. Results are persisted as they complete and
progress is streamed as SSE events.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator

from .config import Settings
from .ollama import OllamaClient, OllamaError
from .repository import RunRepository
from .schemas import RunParams
from .suites import Suite


def sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _model_vram_mb(client: OllamaClient, model: str) -> int | None:
    for m in await client.running_models():
        if m.get("name") == model or m.get("model") == model:
            vram = m.get("size_vram")
            return int(vram / 1e6) if vram else None
    return None


async def run_suite(
    suite: Suite,
    models: list[str],
    params: RunParams,
    repo: RunRepository,
    settings: Settings,
    *,
    run_id: int,
    server: str = "",
    unload_between: bool = True,
) -> AsyncIterator[str]:
    client = OllamaClient(settings, base_url=server or None)
    options = params.to_options()

    yield sse({"type": "run_start", "run_id": run_id, "suite": suite.key, "models": models})
    repo.set_status(run_id, "running")
    previous: str | None = None

    try:
        for model in models:
            if unload_between and previous:
                await client.unload(previous)
            previous = model

            yield sse({"type": "model_start", "model": model})
            vram_mb: int | None = None
            scores: list[float] = []
            tps_list: list[float] = []

            for idx, task in enumerate(suite.tasks):
                yield sse({"type": "task_start", "model": model, "task_id": task.id})
                started = time.perf_counter()
                try:
                    chunk = await client.chat(
                        model,
                        [{"role": "user", "content": task.prompt}],
                        options,
                        think=params.think,
                    )
                    if idx == 0:
                        vram_mb = await _model_vram_mb(client, model)
                    content = chunk.content
                    score, notes = task.score(content)
                    latency_ms = round((time.perf_counter() - started) * 1000, 1)
                    tok_s = None
                    if chunk.eval_count and chunk.eval_duration_ns:
                        tok_s = round(chunk.eval_count / (chunk.eval_duration_ns / 1e9), 2)
                        tps_list.append(tok_s)
                    scores.append(score)
                    repo.add_result(
                        run_id,
                        model=model,
                        task_id=task.id,
                        category=task.category,
                        lang=task.lang,
                        content=content,
                        score=score,
                        notes=", ".join(notes),
                        latency_ms=latency_ms,
                        tokens=chunk.eval_count,
                        tok_s=tok_s,
                        vram_mb=vram_mb,
                    )
                    yield sse(
                        {
                            "type": "task_done",
                            "model": model,
                            "task_id": task.id,
                            "score": round(score, 3),
                            "latency_ms": latency_ms,
                            "tokens": chunk.eval_count,
                            "tok_s": tok_s,
                        }
                    )
                except OllamaError as exc:
                    repo.add_result(
                        run_id, model=model, task_id=task.id, category=task.category,
                        lang=task.lang, content="", score=0.0, notes="error", error=str(exc),
                    )
                    scores.append(0.0)
                    yield sse(
                        {"type": "error", "model": model, "task_id": task.id, "detail": str(exc)}
                    )
                except asyncio.CancelledError:
                    raise

            avg = sum(scores) / len(scores) if scores else 0.0
            yield sse(
                {
                    "type": "model_done",
                    "model": model,
                    "avg_score": round(avg, 3),
                    "avg_tok_s": round(sum(tps_list) / len(tps_list), 2) if tps_list else None,
                    "vram_mb": vram_mb,
                }
            )

        if unload_between and previous:
            await client.unload(previous)
        repo.set_status(run_id, "done")
        yield sse({"type": "all_done", "run_id": run_id})
    except asyncio.CancelledError:
        repo.set_status(run_id, "error")
        raise
    except Exception as exc:  # pragma: no cover - defensive
        repo.set_status(run_id, "error")
        yield sse({"type": "error", "model": "", "task_id": "", "detail": str(exc)})
