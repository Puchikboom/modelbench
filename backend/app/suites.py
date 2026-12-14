"""Evaluation suites.

A suite is a named, versioned set of tasks. Each task has a prompt and a list of
deterministic checks. Suites are code-defined so they are reproducible and
reviewable in git.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import scoring as sc


@dataclass(frozen=True)
class Check:
    name: str
    fn: sc.CheckFn


@dataclass(frozen=True)
class Task:
    id: str
    category: str
    lang: str
    prompt: str
    checks: tuple[Check, ...] = ()

    def score(self, text: str) -> tuple[float, list[str]]:
        if not self.checks:
            return 1.0, []
        scores, notes = [], []
        for c in self.checks:
            s, n = c.fn(text)
            scores.append(s)
            notes.append(f"{c.name}:{s:.2f}" + (f" ({n})" if n else ""))
        return sum(scores) / len(scores), notes


@dataclass(frozen=True)
class Suite:
    key: str
    name: str
    description: str
    tasks: tuple[Task, ...] = field(default_factory=tuple)


SUITES: dict[str, Suite] = {
    "core": Suite(
        key="core",
        name="Core capabilities",
        description="A small, deterministic mix: code, instructions, ES/EN, JSON, arithmetic.",
        tasks=(
            Task(
                id="code_python",
                category="Generación de código",
                lang="en",
                prompt=(
                    "Write a Python function `is_prime(n)` that returns True if n is prime. "
                    "Reply with a single ```python code block only."
                ),
                checks=(
                    Check("fence", sc.has_code_fence),
                    Check("def", sc.has_def("is_prime")),
                    Check("return", sc.has_keyword("return")),
                ),
            ),
            Task(
                id="instruction_3lines",
                category="Comprensión de instrucciones",
                lang="en",
                prompt=(
                    "List exactly 3 primary colors, one per line, no numbering and no extra text."
                ),
                checks=(Check("exactly3", sc.exactly_n_lines(3)), Check("nodigits", sc.no_digits)),
            ),
            Task(
                id="spanish",
                category="Respuesta en español",
                lang="es",
                prompt="Explica en dos frases qué es una base de datos relacional.",
                checks=(Check("spanish", sc.language_markers(sc.SPANISH)),),
            ),
            Task(
                id="english",
                category="Respuesta en inglés",
                lang="en",
                prompt="Explain in two sentences what a relational database is.",
                checks=(Check("english", sc.language_markers(sc.ENGLISH)),),
            ),
            Task(
                id="json_output",
                category="Salida estructurada (JSON)",
                lang="en",
                prompt='Return a JSON object with exactly the keys "name" and "age". No prose.',
                checks=(Check("json", sc.json_with_keys("name", "age")),),
            ),
            Task(
                id="math",
                category="Precisión (aritmética)",
                lang="en",
                prompt="What is 17 * 23? Answer with the number only.",
                checks=(Check("391", sc.contains("391")),),
            ),
        ),
    ),
    "reasoning": Suite(
        key="reasoning",
        name="Reasoning & precision",
        description="Multi-step arithmetic and constraint following.",
        tasks=(
            Task(
                id="chain_math",
                category="Razonamiento multi-paso",
                lang="en",
                prompt=(
                    "A shop sells pens at 3 for 12 dollars. How much do 9 pens cost? "
                    "Answer with the number only."
                ),
                checks=(Check("36", sc.contains("36")),),
            ),
            Task(
                id="constraint_word_limit",
                category="Restricción de formato",
                lang="en",
                prompt="Describe the ocean in at most 12 words.",
                checks=(Check("<=12", sc.word_count_at_most(12)),),
            ),
            Task(
                id="logic_order",
                category="Orden lógico",
                lang="en",
                prompt=(
                    "Put these steps in order, one per line, no numbering: Boil water, Add tea, "
                    "Pour water, Steep."
                ),
                checks=(Check("exactly4", sc.exactly_n_lines(4)), Check("nodigits", sc.no_digits)),
            ),
        ),
    ),
    "code": Suite(
        key="code",
        name="Code generation",
        description="Small, verifiable programming tasks.",
        tasks=(
            Task(
                id="fizzbuzz",
                category="Generación de código",
                lang="en",
                prompt=(
                    "Write a Python function `fizzbuzz(n)` returning a list of strings for 1..n "
                    "using Fizz/Buzz/FizzBuzz rules. Reply with a single ```python code block."
                ),
                checks=(
                    Check("fence", sc.has_code_fence),
                    Check("def", sc.has_def("fizzbuzz")),
                    Check("fizz", sc.contains("Fizz")),
                    Check("buzz", sc.contains("Buzz")),
                ),
            ),
            Task(
                id="reverse_string",
                category="Generación de código",
                lang="en",
                prompt=(
                    "Write a Python function `reverse(s)` that returns the string reversed. "
                    "Reply with a single ```python code block."
                ),
                checks=(
                    Check("def", sc.has_def("reverse")),
                    Check("return", sc.has_keyword("return")),
                ),
            ),
        ),
    ),
}


def get_suite(key: str) -> Suite | None:
    return SUITES.get(key)


def list_suites() -> list[Suite]:
    return list(SUITES.values())
