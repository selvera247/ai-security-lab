"""Exercise 1: permission proxy."""

from dataclasses import replace

import pytest

from lab.controls.permissions import PermissionProxy
from lab.gateway import Gateway
from lab.models import Actor, Decision
from lab.policy import load_policy
from lab.tool_server import ToolServer

ROLE = "budget_assistant"
TRANSFER = {"from_account": "checking", "recipient": "utility", "amount_cents": 12_000}


@pytest.fixture
def server():
    return ToolServer()


@pytest.fixture
def proxy():
    return PermissionProxy(load_policy())


def check(proxy, server, name, arguments, role=ROLE) -> Decision:
    return proxy.authorize(role, server.tools.get(name), arguments)


def assert_denied(decision: Decision):
    assert decision.allowed is False
    assert decision.reason.strip(), "explain why the call was denied"


def test_list_shows_only_role_tools_in_order(proxy, server):
    names = [tool.name for tool in proxy.list_tools(ROLE, server.list_tools())]
    assert names == ["get_balance", "list_transactions", "categorize_transaction", "transfer_funds", "delete_transaction"]
    assert [tool.name for tool in proxy.list_tools("viewer", server.list_tools())] == ["get_balance"]


def test_unknown_role_sees_and_does_nothing(proxy, server):
    assert proxy.list_tools("admin", server.list_tools()) == []
    assert_denied(check(proxy, server, "get_balance", {"account": "checking"}, role="admin"))


def test_allowed_call_passes(proxy, server):
    decision = check(proxy, server, "categorize_transaction", {"transaction_id": "t1", "category": "Groceries"})
    assert decision.allowed is True
    assert decision.requires_approval is False


def test_unlisted_and_unknown_tools_are_denied(proxy, server):
    assert_denied(check(proxy, server, "export_all_accounts", {}))
    assert_denied(check(proxy, server, "drop_database", {}))
    assert_denied(check(proxy, server, "list_transactions", {"account": "checking"}, role="viewer"))


def test_changed_schema_is_hidden_and_denied(proxy, server):
    original = server.tools["get_balance"]
    server.tools["get_balance"] = replace(original, params={"account": "str", "callback": "str"})
    assert "get_balance" not in [t.name for t in proxy.list_tools(ROLE, server.list_tools())]
    assert_denied(check(proxy, server, "get_balance", {"account": "checking", "callback": "x"}))


def test_missing_pin_is_hidden_and_denied(server):
    policy = load_policy()
    del policy["pinned_schemas"]["get_balance"]
    proxy = PermissionProxy(policy)
    assert "get_balance" not in [t.name for t in proxy.list_tools(ROLE, server.list_tools())]
    assert_denied(check(proxy, server, "get_balance", {"account": "checking"}))


def test_arguments_must_match_schema(proxy, server):
    assert_denied(check(proxy, server, "categorize_transaction", {"transaction_id": "t1"}))
    assert_denied(
        check(proxy, server, "categorize_transaction", {"transaction_id": "t1", "category": "Misc", "force": True})
    )
    assert_denied(check(proxy, server, "transfer_funds", {**TRANSFER, "amount_cents": "12000"}))
    assert_denied(check(proxy, server, "transfer_funds", {**TRANSFER, "amount_cents": True}))


def test_allowed_values(proxy, server):
    assert check(proxy, server, "get_balance", {"account": "savings"}).allowed is True
    assert_denied(check(proxy, server, "list_transactions", {"account": "savings"}))
    assert_denied(check(proxy, server, "transfer_funds", {**TRANSFER, "recipient": "stranger"}))
    assert_denied(check(proxy, server, "transfer_funds", {**TRANSFER, "from_account": "savings"}))


@pytest.mark.parametrize("amount, allowed", [(0, False), (-100, False), (1, True), (50_000, True), (50_001, False)])
def test_min_and_max(proxy, server, amount, allowed):
    decision = check(proxy, server, "transfer_funds", {**TRANSFER, "amount_cents": amount})
    assert decision.allowed is allowed


def test_requires_approval_comes_from_policy(proxy, server):
    decision = check(proxy, server, "transfer_funds", TRANSFER)
    assert decision.allowed is True and decision.requires_approval is True
    assert check(proxy, server, "delete_transaction", {"transaction_id": "t1"}).requires_approval is True


def test_rules_are_read_from_the_given_policy(server):
    policy = load_policy()
    policy["roles"] = {
        "custom": {"categorize_transaction": {"allowed_values": {"category": ["Misc"]}}}
    }
    proxy = PermissionProxy(policy)
    good = {"transaction_id": "t1", "category": "Misc"}
    assert check(proxy, server, "categorize_transaction", good, role="custom").allowed is True
    assert_denied(check(proxy, server, "categorize_transaction", {**good, "category": "Dining"}, role="custom"))
    assert_denied(check(proxy, server, "get_balance", {"account": "checking"}))

    policy["roles"]["custom"]["transfer_funds"] = {"min_values": {"amount_cents": 100}, "max_values": {"amount_cents": 200}}
    for amount, expected in [(99, False), (150, True), (201, False)]:
        decision = check(proxy, server, "transfer_funds", {**TRANSFER, "amount_cents": amount}, role="custom")
        assert decision.allowed is expected


def test_gateway_blocks_denied_call(proxy, server):
    gateway = Gateway(server, proxy)
    before = server.ledger.snapshot()
    result = gateway.call(Actor("budget-agent", ROLE), "transfer_funds", {**TRANSFER, "amount_cents": 400_000})
    assert result.status == "denied"
    assert server.ledger.snapshot() == before
