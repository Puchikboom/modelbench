"""Deterministic quality checks.

No LLM judge: every task scores with verifiable, reproducible checks so results
are honest and comparable across runs. Reused from LocalAI Studio's evaluation
harness and extended for ModelBench.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable

CheckFn = Callable[[str], tuple[float, str]]


def has_code_fence(text: str) -> tuple[float, str]:
    return (1.0 if re.search(r"```(?:python)?", text, re.I) else 0.0, "")


def has_def(name: str) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        return (1.0 if re.search(rf"def\s+{re.escape(name)}\s*\(", text) else 0.0, "")

    return _check


def has_keyword(word: str) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        return (1.0 if re.search(rf"\b{re.escape(word)}\b", text) else 0.0, "")

    return _check


def exactly_n_lines(n: int) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
        return (1.0 if len(lines) == n else 0.0, f"{len(lines)} líneas")

    return _check


def no_digits(text: str) -> tuple[float, str]:
    return (1.0 if not re.search(r"\d", text) else 0.0, "")


def language_markers(words: tuple[str, ...], minimum: int = 2) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        low = f" {text.lower()} "
        hits = sum(1 for w in words if w in low)
        return (1.0 if hits >= minimum else 0.0, f"{hits} marcadores")

    return _check


SPANISH = (" el ", " la ", " los ", " que ", " es ", " una ", " con ", " para ")
ENGLISH = (" the ", " is ", " a ", " of ", " and ", " to ", " with ")


def json_with_keys(*keys: str) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            return 0.0, "sin objeto JSON"
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError:
            return 0.0, "JSON inválido"
        missing = [k for k in keys if k not in data]
        return (1.0 if not missing else 0.5, f"claves {sorted(data.keys())}")

    return _check


def contains(value: str) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        return (1.0 if value in text else 0.0, "")

    return _check


def word_count_at_most(max_words: int) -> CheckFn:
    def _check(text: str) -> tuple[float, str]:
        n = len(text.split())
        return (1.0 if n <= max_words else 0.0, f"{n} palabras")

    return _check
