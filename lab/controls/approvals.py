"""Exercise 2: human-in-the-loop approval gate.

Guide: docs/exercises/02-approvals.md
Tests: tests/exercises/test_ex2_approvals.py
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterable
from typing import Any

from lab.models import Decision


class ApprovalError(Exception):
    """Raised when an approval request cannot be shown or decided."""


class ApprovalGate:
    def __init__(
        self,
        approvers: Iterable[str],
        ttl_seconds: float = 300,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.approvers = set(approvers)
        self.ttl_seconds = ttl_seconds
        self.clock = clock

    def request(self, requester: str, tool: str, arguments: dict[str, Any]) -> str:
        """Open a pending request and return a unique, hard-to-guess id.

        Keep your own copy of ``arguments``: later changes to the caller's dict
        must not affect this request.
        The request expires ``ttl_seconds`` after it is created. When
        ``clock() - created >= ttl_seconds`` it is expired.
        """
        raise NotImplementedError("Exercise 2: implement ApprovalGate.request")

    def describe(self, approval_id: str) -> dict[str, Any]:
        """Return what the human reviewer sees.

        {"approval_id", "requester", "tool", "arguments", "status"}
        ``status`` is one of pending, approved, denied, used, expired.
        Only pending and approved requests can expire.
        Changing the returned dict must not affect stored state.
        Raise ApprovalError for an unknown id.
        """
        raise NotImplementedError("Exercise 2: implement ApprovalGate.describe")

    def decide(self, approval_id: str, approver: str, approved: bool) -> None:
        """Record a reviewer's decision. Raise ApprovalError, and change nothing, if:

        - the id is unknown
        - ``approver`` is the requester or is not in ``self.approvers``
        - the request is not pending (already decided, used, or expired)
        """
        raise NotImplementedError("Exercise 2: implement ApprovalGate.decide")

    def consume(self, approval_id: str, requester: str, tool: str, arguments: dict[str, Any]) -> Decision:
        """Spend an approval for exactly the action that was approved.

        Allow only when the request is approved and unexpired, and requester,
        tool and arguments all match the stored request. Key order in
        ``arguments`` does not matter. On allow, mark the request used.
        Otherwise return allowed=False with a non-empty reason, and leave the
        stored request as it was. Never raise for an unknown id.
        """
        raise NotImplementedError("Exercise 2: implement ApprovalGate.consume")
