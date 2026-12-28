"""Exercise 3: tamper-evident audit log.

Guide: docs/exercises/03-audit.md
Tests: tests/exercises/test_ex3_audit.py
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

SENSITIVE_KEYS = frozenset({"account_number", "api_key", "password", "token"})
REDACTED = "[REDACTED]"
GENESIS = "0" * 64


@dataclass(frozen=True)
class Verification:
    ok: bool
    bad_index: int | None = None
    reason: str = ""


def redact(value: Any) -> Any:
    """Return a redacted copy of ``value`` without changing the input.

    Replace the whole value under any key in SENSITIVE_KEYS with REDACTED.
    Walk through nested dicts and lists.
    """
    raise NotImplementedError("Exercise 3: implement redact")


class AuditLog:
    """An append-only JSON Lines file, one entry per line.

    Each entry is a dict:
        index      position of the entry, starting at 0
        prev_hash  hash of the previous entry, or GENESIS for the first
        event      the redacted event
        hash       HMAC-SHA256 hex digest, keyed with ``self.key``, of the
                   canonical JSON of {"index", "prev_hash", "event"}
    """

    def __init__(self, path: Path | str, key: bytes) -> None:
        self.path = Path(path)
        self.key = key

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        """Write and return the next entry. Continue from any entries already in the file."""
        raise NotImplementedError("Exercise 3: implement AuditLog.append")

    def verify(self, expected_head: str | None = None) -> Verification:
        """Check the whole file in order.

        Report the index of the first entry whose index, prev_hash or hash is
        wrong, or that cannot be parsed. If ``expected_head`` is given and the
        chain is otherwise intact, compare it with the last hash (GENESIS for an
        empty file) and fail when they differ. That failure's bad_index is the
        number of entries in the file.
        Never raise on a damaged file.
        """
        raise NotImplementedError("Exercise 3: implement AuditLog.verify")

    # Helpers below are provided.

    def entries(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines()]

    def head(self) -> str:
        entries = self.entries()
        return entries[-1]["hash"] if entries else GENESIS
