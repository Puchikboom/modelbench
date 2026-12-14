"""Suite catalogue endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..schemas import SuiteInfo, TaskInfo
from ..suites import get_suite, list_suites

router = APIRouter(prefix="/suites", tags=["suites"])


def _to_info(suite) -> SuiteInfo:
    return SuiteInfo(
        key=suite.key,
        name=suite.name,
        description=suite.description,
        task_count=len(suite.tasks),
        tasks=[
            TaskInfo(
                id=t.id, category=t.category, lang=t.lang, prompt=t.prompt,
                checks=[c.name for c in t.checks],
            )
            for t in suite.tasks
        ],
    )


@router.get("", response_model=list[SuiteInfo])
def suites() -> list[SuiteInfo]:
    return [_to_info(s) for s in list_suites()]


@router.get("/{key}", response_model=SuiteInfo)
def suite(key: str) -> SuiteInfo:
    s = get_suite(key)
    if s is None:
        raise HTTPException(status_code=404, detail="Suite no encontrada")
    return _to_info(s)
