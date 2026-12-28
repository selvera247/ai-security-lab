"""Summarize how many exercise tests pass.

    python -m lab.demo.progress
"""

from __future__ import annotations

import contextlib
import io
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXERCISES = [
    ("1. Permission proxy", "tests/exercises/test_ex1_permissions.py"),
    ("2. Approval gate", "tests/exercises/test_ex2_approvals.py"),
    ("3. Audit log", "tests/exercises/test_ex3_audit.py"),
]


class Counter:
    def __init__(self) -> None:
        self.results: dict[str, bool] = {}

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        if report.failed:
            self.results[report.nodeid] = False
        elif report.when == "call":
            self.results.setdefault(report.nodeid, report.passed)


def count(path: str) -> tuple[int, int]:
    counter = Counter()
    with contextlib.redirect_stdout(io.StringIO()):
        pytest.main([str(ROOT / path), "-q", "-p", "no:cacheprovider"], plugins=[counter])
    return sum(counter.results.values()), len(counter.results)


def main() -> None:
    for title, path in EXERCISES:
        done, total = count(path)
        filled = round(20 * done / total) if total else 0
        print(f"{title:<22} [{'#' * filled}{'.' * (20 - filled)}] {done}/{total}")


if __name__ == "__main__":
    main()
