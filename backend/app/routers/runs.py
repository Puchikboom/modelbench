"""Run endpoints: create + stream, list, read, delete, export."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse, StreamingResponse

from ..config import Settings
from ..deps import get_runs, get_settings
from ..repository import RunRepository
from ..runner import run_suite
from ..schemas import RunCreate, RunDetail, RunSummary
from ..suites import get_suite

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("", response_model=list[RunSummary])
def list_runs(repo: RunRepository = Depends(get_runs)):
    return repo.list()


@router.get("/{run_id}", response_model=RunDetail)
def get_run(run_id: int, repo: RunRepository = Depends(get_runs)):
    run = repo.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Ejecución no encontrada")
    return run


@router.delete("/{run_id}", status_code=204)
def delete_run(run_id: int, repo: RunRepository = Depends(get_runs)):
    if not repo.delete(run_id):
        raise HTTPException(status_code=404, detail="Ejecución no encontrada")


@router.post("")
async def create_run(
    payload: RunCreate,
    repo: RunRepository = Depends(get_runs),
    settings: Settings = Depends(get_settings),
):
    suite = get_suite(payload.suite)
    if suite is None:
        raise HTTPException(status_code=404, detail=f"Suite '{payload.suite}' no encontrada")
    run = repo.create(payload.suite, payload.models, payload.params)

    async def stream():
        async for event in run_suite(
            suite, payload.models, payload.params, repo, settings,
            run_id=run["id"], server=payload.server, unload_between=payload.unload_between,
        ):
            yield event

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{run_id}/export")
def export_run(run_id: int, format: str = "md", repo: RunRepository = Depends(get_runs)):
    run = repo.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Ejecución no encontrada")
    if format == "json":
        return run
    if format == "csv":
        return PlainTextResponse(_to_csv(run), media_type="text/csv; charset=utf-8")
    return PlainTextResponse(_to_markdown(run), media_type="text/markdown; charset=utf-8")


def _to_csv(run: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "run", "model", "task", "category", "lang",
            "score", "latency_ms", "tokens", "tok_s", "vram_mb",
        ]
    )
    for r in run["results"]:
        writer.writerow(
            [run["id"], r["model"], r["task_id"], r["category"], r["lang"], r["score"],
             r["latency_ms"], r["tokens"], r["tok_s"], r["vram_mb"]]
        )
    return buf.getvalue()


def _to_markdown(run: dict) -> str:
    lines = [
        f"# ModelBench run #{run['id']}",
        "",
        f"- Suite: `{run['suite_key']}`",
        f"- Models: {', '.join(f'`{m}`' for m in run['models'])}",
        f"- Params: temperature={run['params'].temperature}, top_p={run['params'].top_p}, "
        f"num_ctx={run['params'].num_ctx}, think={run['params'].think}",
        "",
        "## Scores",
        "",
        "| Model | Avg score | Avg latency (ms) | Avg tok/s | VRAM (MB) |",
        "|---|---|---|---|---|",
    ]
    for s in run["scores"]:
        lines.append(
            f"| `{s['model']}` | {s['avg_score']:.3f} | {s['avg_latency_ms']:.0f} | "
            f"{s['avg_tok_s'] if s['avg_tok_s'] is not None else '-'} | {s['vram_mb'] or '-'} |"
        )
    lines += [
        "",
        "## Results",
        "",
        "| Model | Task | Score | tok/s | ms |",
        "|---|---|---|---|---|",
    ]
    for r in run["results"]:
        lines.append(
            f"| `{r['model']}` | {r['task_id']} | {r['score']:.2f} | "
            f"{r['tok_s'] if r['tok_s'] is not None else '-'} | {r['latency_ms'] or '-'} |"
        )
    return "\n".join(lines)
