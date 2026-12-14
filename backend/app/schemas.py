"""Pydantic schemas for ModelBench."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RunParams(BaseModel):
    temperature: float = Field(0.2, ge=0.0, le=2.0)
    top_p: float = Field(0.9, ge=0.0, le=1.0)
    num_ctx: int = Field(4096, ge=128, le=131072)
    think: bool = False
    num_gpu: int | None = Field(None, ge=-1)

    def to_options(self) -> dict:
        opts = {"temperature": self.temperature, "top_p": self.top_p, "num_ctx": self.num_ctx}
        if self.num_gpu is not None:
            opts["num_gpu"] = self.num_gpu
        return opts


class RunCreate(BaseModel):
    suite: str = Field(..., min_length=1, max_length=60)
    models: list[str] = Field(..., min_length=1, max_length=8)
    params: RunParams = Field(default_factory=RunParams)
    unload_between: bool = True
    server: str = Field("", max_length=300)


class TaskInfo(BaseModel):
    id: str
    category: str
    lang: str
    prompt: str
    checks: list[str]


class SuiteInfo(BaseModel):
    key: str
    name: str
    description: str
    task_count: int
    tasks: list[TaskInfo]


class ResultOut(BaseModel):
    id: int
    model: str
    task_id: str
    category: str
    lang: str
    content: str
    score: float
    notes: str
    latency_ms: float | None = None
    tokens: int | None = None
    tok_s: float | None = None
    vram_mb: int | None = None
    error: str | None = None


class ModelScore(BaseModel):
    model: str
    avg_score: float
    avg_latency_ms: float
    avg_tok_s: float | None = None
    vram_mb: int | None = None
    tasks: int


class RunSummary(BaseModel):
    id: int
    suite_key: str
    models: list[str]
    status: Literal["pending", "running", "done", "error"]
    created_at: datetime
    finished_at: datetime | None = None
    params: RunParams


class RunDetail(RunSummary):
    results: list[ResultOut]
    scores: list[ModelScore]


class ServerInfo(BaseModel):
    name: str
    url: str
    kind: Literal["local", "remote"]
    reachable: bool
    version: str | None = None
    models_count: int = 0


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    ollama_reachable: bool
    models_count: int
