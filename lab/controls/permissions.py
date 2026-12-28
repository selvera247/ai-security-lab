"""Exercise 1: permission proxy.

Guide: docs/exercises/01-permissions.md
Tests: tests/exercises/test_ex1_permissions.py
"""

from __future__ import annotations

from typing import Any

from lab.models import Decision, ToolSpec


class PermissionProxy:
    def __init__(self, policy: dict[str, Any]) -> None:
        self.policy = policy

    def list_tools(self, role: str, tools: list[ToolSpec]) -> list[ToolSpec]:
        """Return only the tools ``role`` may see, keeping the original order.

        A tool is visible when both are true:
        - it appears in ``policy["roles"][role]``
        - ``tool.schema_sha256()`` equals ``policy["pinned_schemas"][tool.name]``

        An unknown role sees nothing. A tool with no pin is hidden.
        """
        raise NotImplementedError("Exercise 1: implement PermissionProxy.list_tools")

    def authorize(self, role: str, tool: ToolSpec | None, arguments: dict[str, Any]) -> Decision:
        """Decide whether ``role`` may call ``tool`` with ``arguments``.

        ``tool`` is None when the server has no tool by the requested name.
        Deny unless all of these hold:
        - the tool exists and is visible under ``list_tools`` rules
        - ``validate_arguments(tool, arguments)`` from lab.tool_server passes
        - every ``allowed_values`` entry: the argument is one of the listed values
        - every ``min_values`` entry: the argument is >= the limit
        - every ``max_values`` entry: the argument is <= the limit

        A denial has ``allowed=False`` and a non-empty ``reason``.
        An allow has ``allowed=True`` and copies ``requires_approval`` from the
        tool's rule (default False).
        """
        raise NotImplementedError("Exercise 1: implement PermissionProxy.authorize")
