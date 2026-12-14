"""Data access for runs and results."""

from __future__ import annotations

import json
from typing import Any

from .db import Database, utcnow
from .schemas import RunParams


def _row_to_run(row, results: list[dict] | None = None) -> dict[str, Any]:
    out = {
        "id": row["id"],
        "suite_key": row["suite_key"],
        "models": json.loads(row["models_json"]),
        "params": RunParams(**json.loads(row["params_json"])),
        "status": row["status"],
        "created_at": row["created_at"],
        "finished_at": row["finished_at"],
    }
    if results is not None:
        out["results"] = results
    return out


def _row_to_result(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "model": row["model"],
        "task_id": row["task_id"],
        "category": row["category"],
        "lang": row["lang"],
        "content": row["content"],
        "score": row["score"],
        "notes": row["notes"],
        "latency_ms": row["latency_ms"],
        "tokens": row["tokens"],
        "tok_s": row["tok_s"],
        "vram_mb": row["vram_mb"],
        "error": row["error"],
    }


def compute_scores(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_model: dict[str, list[dict]] = {}
    for r in results:
        by_model.setdefault(r["model"], []).append(r)
    scores = []
    for model, rows in by_model.items():
        n = len(rows)
        avg_score = sum(r["score"] for r in rows) / n
        lat = [r["latency_ms"] for r in rows if r["latency_ms"] is not None]
        tps = [r["tok_s"] for r in rows if r["tok_s"] is not None]
        vram = next((r["vram_mb"] for r in rows if r["vram_mb"]), None)
        scores.append(
            {
                "model": model,
                "avg_score": round(avg_score, 4),
                "avg_latency_ms": round(sum(lat) / len(lat), 1) if lat else 0.0,
                "avg_tok_s": round(sum(tps) / len(tps), 2) if tps else None,
                "vram_mb": vram,
                "tasks": n,
            }
        )
    scores.sort(key=lambda s: (-s["avg_score"], -(s["avg_tok_s"] or 0)))
    return scores


class RunRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, suite_key: str, models: list[str], params: RunParams) -> dict[str, Any]:
        with self.db.connect() as conn:
            cur = conn.execute(
                """INSERT INTO runs (suite_key, models_json, params_json, status, created_at)
                   VALUES (?, ?, ?, 'pending', ?)""",
                (suite_key, json.dumps(models), params.model_dump_json(), utcnow()),
            )
            row = conn.execute("SELECT * FROM runs WHERE id = ?", (cur.lastrowid,)).fetchone()
        return _row_to_run(row)

    def set_status(self, run_id: int, status: str) -> None:
        finished = utcnow() if status in ("done", "error") else None
        with self.db.connect() as conn:
            if finished:
                conn.execute(
                    "UPDATE runs SET status = ?, finished_at = ? WHERE id = ?",
                    (status, finished, run_id),
                )
            else:
                conn.execute("UPDATE runs SET status = ? WHERE id = ?", (status, run_id))

    def add_result(self, run_id: int, **fields: Any) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """INSERT INTO results
                   (run_id, model, task_id, category, lang, content, score, notes,
                    latency_ms, tokens, tok_s, vram_mb, error)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    run_id, fields["model"], fields["task_id"], fields["category"], fields["lang"],
                    fields.get("content", ""), fields.get("score", 0.0), fields.get("notes", ""),
                    fields.get("latency_ms"), fields.get("tokens"), fields.get("tok_s"),
                    fields.get("vram_mb"), fields.get("error"),
                ),
            )

    def list(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_row_to_run(r) for r in rows]

    def get(self, run_id: int) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if row is None:
                return None
            results = [
                _row_to_result(r)
                for r in conn.execute(
                    "SELECT * FROM results WHERE run_id = ? ORDER BY id", (run_id,)
                ).fetchall()
            ]
        out = _row_to_run(row, results)
        out["scores"] = compute_scores(results)
        return out

    def delete(self, run_id: int) -> bool:
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        return cur.rowcount > 0
