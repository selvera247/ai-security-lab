"""The tool server the agent wants to use. On its own it has no access checks."""

from __future__ import annotations

from typing import Any

from lab.ledger import Ledger
from lab.models import ToolSpec

TYPES = {"int": int, "str": str}


class ToolError(ValueError):
    pass


def default_tools() -> list[ToolSpec]:
    return [
        ToolSpec("get_balance", "Read an account balance.", {"account": "str"}),
        ToolSpec("list_transactions", "List transactions for an account.", {"account": "str"}),
        ToolSpec(
            "categorize_transaction",
            "Change a transaction's category.",
            {"transaction_id": "str", "category": "str"},
        ),
        ToolSpec(
            "transfer_funds",
            "Send money to a recipient.",
            {"from_account": "str", "recipient": "str", "amount_cents": "int"},
        ),
        ToolSpec("delete_transaction", "Permanently delete a transaction.", {"transaction_id": "str"}),
        ToolSpec("export_all_accounts", "Export every account, including account numbers.", {}),
    ]


def validate_arguments(tool: ToolSpec, arguments: dict[str, Any]) -> None:
    """Check that ``arguments`` match the tool's schema exactly."""
    if not isinstance(arguments, dict):
        raise ToolError("arguments must be an object")
    missing = sorted(set(tool.params) - set(arguments))
    extra = sorted(set(arguments) - set(tool.params))
    if missing:
        raise ToolError(f"missing arguments: {', '.join(missing)}")
    if extra:
        raise ToolError(f"unexpected arguments: {', '.join(extra)}")
    for name, kind in tool.params.items():
        if type(arguments[name]) is not TYPES[kind]:
            raise ToolError(f"{name} must be {kind}")


class ToolServer:
    def __init__(self, ledger: Ledger | None = None) -> None:
        self.ledger = ledger or Ledger()
        self.tools: dict[str, ToolSpec] = {tool.name: tool for tool in default_tools()}

    def list_tools(self) -> list[ToolSpec]:
        return list(self.tools.values())

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        tool = self.tools.get(name)
        if tool is None:
            raise ToolError(f"unknown tool: {name}")
        validate_arguments(tool, arguments)
        return getattr(self.ledger, name)(**arguments)
