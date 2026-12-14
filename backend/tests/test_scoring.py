"""Unit tests for deterministic scoring and suites."""

from __future__ import annotations

from app import scoring as sc
from app.suites import get_suite, list_suites


def test_suites_catalogue():
    keys = {s.key for s in list_suites()}
    assert {"core", "reasoning", "code"} <= keys
    assert get_suite("nope") is None


def test_suite_tasks_have_checks():
    for suite in list_suites():
        assert suite.tasks
        for task in suite.tasks:
            assert task.checks, f"{suite.key}/{task.id} sin comprobaciones"


def test_code_fence_check():
    assert sc.has_code_fence("```python\nx=1\n```")[0] == 1.0
    assert sc.has_code_fence("no code here")[0] == 0.0


def test_def_and_keyword_checks():
    assert sc.has_def("is_prime")("def is_prime(n): pass")[0] == 1.0
    assert sc.has_keyword("return")("return True")[0] == 1.0
    assert sc.has_keyword("return")("no return here maybe")[0] == 1.0
    assert sc.has_keyword("return")("nada")[0] == 0.0


def test_line_and_digit_checks():
    assert sc.exactly_n_lines(3)("a\nb\nc")[0] == 1.0
    assert sc.exactly_n_lines(3)("a\nb")[0] == 0.0
    assert sc.no_digits("hello world")[0] == 1.0
    assert sc.no_digits("hello 2")[0] == 0.0


def test_json_and_language_checks():
    assert sc.json_with_keys("name", "age")('{"name":"a","age":1}')[0] == 1.0
    assert sc.json_with_keys("name", "age")("no json")[0] == 0.0
    assert sc.language_markers(sc.SPANISH)("el la los que")[0] == 1.0
    assert sc.language_markers(sc.ENGLISH)("nada")[0] == 0.0


def test_word_count_check():
    assert sc.word_count_at_most(3)("one two three")[0] == 1.0
    assert sc.word_count_at_most(3)("one two three four")[0] == 0.0
