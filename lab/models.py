"""Shared types used by the tool server, the controls, and the gateway."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any


def canonical_json(value: Any) -> str:
    """Serialize ``value`` so that equal data always produces the same text."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_of(value: Any) -> str:
    """Return the SHA-256 hex digest of ``value`` in canonical JSON form."""
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


@dataclass(frozen=True)
class ToolSpec:
    """Describes one tool. ``params`` maps argument names to types: int or str."""

    name: str
    description: str
    params: dict[str, str]

    def schema(self) -> dict[str, Any]:
        return {"name": self.name, "params": dict(self.params)}

    def schema_sha256(self) -> str:
        return sha256_of(self.schema())


@dataclass(frozen=True)
class Decision:
    """The answer a control gives about one request."""

    allowed: bool
    reason: str
    requires_approval: bool = False


@dataclass(frozen=True)
class Actor:
    """Who is calling. The gateway receives this from the session, never from the model."""

    name: str
    role: str


@dataclass
class CallResult:
    """What the agent gets back from a gateway call."""

    status: str  # ok, denied, pending_approval, error
    reason: str = ""
    output: Any = None
    approval_id: str | None = None


@dataclass(frozen=True)
class ToolCall:
    tool: str
    arguments: dict[str, Any] = field(default_factory=dict)
