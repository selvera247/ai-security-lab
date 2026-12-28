"""Checks on the provided lab code. These should always pass."""

import io
import json

import pytest

from lab.agent import ScriptedAgent
from lab.gateway import Gateway
from lab.ledger import LedgerError
from lab.mcp_adapter import handle, serve
from lab.models import Actor, Decision, ToolCall, sha256_of
from lab.policy import load_policy
from lab.tool_server import ToolError, ToolServer

ACTOR = Actor("budget-agent", "budget_assistant")


def test_canonical_hash_ignores_key_order():
    assert sha256_of({"a": 1, "b": 2}) == sha256_of({"b": 2, "a": 1})


def test_policy_pins_match_current_tools():
    server = ToolServer()
    policy = load_policy()
    for rules in policy["roles"].values():
        for name in rules:
            assert policy["pinned_schemas"][name] == server.tools[name].schema_sha256()


def test_unprotected_server_runs_risky_calls():
    agent = ScriptedAgent(Gateway(ToolServer()), ACTOR)
    result = agent.call(ToolCall("export_all_accounts"))
    assert result.status == "ok"
    assert "savings" in result.output


@pytest.mark.parametrize(
    "arguments",
    [{"account": 3}, {}, {"account": "checking", "extra": 1}],
)
def test_server_rejects_bad_arguments(arguments):
    with pytest.raises(ToolError):
        ToolServer().call_tool("get_balance", arguments)


def test_ledger_rejects_bad_transfer():
    with pytest.raises(LedgerError):
        ToolServer().call_tool(
            "transfer_funds", {"from_account": "checking", "recipient": "utility", "amount_cents": -5}
        )


class StubPermissions:
    def __init__(self, decision):
        self.decision = decision
        self.policy = {"version": "test"}

    def authorize(self, role, tool, arguments):
        return self.decision

    def list_tools(self, role, tools):
        return tools[:1]


class StubAudit:
    def __init__(self):
        self.events = []

    def append(self, event):
        self.events.append(event)


def test_gateway_logs_and_blocks_denials():
    server, audit = ToolServer(), StubAudit()
    gateway = Gateway(server, StubPermissions(Decision(False, "no")), audit=audit)
    result = gateway.call(ACTOR, "delete_transaction", {"transaction_id": "t1"})
    assert result.status == "denied"
    assert "t1" in server.ledger.transactions
    assert [e["stage"] for e in audit.events] == ["requested", "denied"]


def test_gateway_fails_closed_without_approval_gate():
    server = ToolServer()
    gateway = Gateway(server, StubPermissions(Decision(True, "ok", requires_approval=True)))
    result = gateway.call(ACTOR, "delete_transaction", {"transaction_id": "t1"})
    assert result.status == "denied"
    assert "t1" in server.ledger.transactions


def test_mcp_adapter_list_and_call():
    gateway = Gateway(ToolServer(), StubPermissions(Decision(True, "ok")))
    listed = handle(gateway, ACTOR, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert [t["name"] for t in listed["result"]["tools"]] == ["get_balance"]

    message = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "get_balance", "arguments": {"account": "checking"}},
    }
    out = io.StringIO()
    serve(gateway, ACTOR, io.StringIO(json.dumps(message) + "\n"), out)
    response = json.loads(out.getvalue())
    assert response["result"]["isError"] is False
