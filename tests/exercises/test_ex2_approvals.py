"""Exercise 2: approval gate."""

import pytest

from lab.controls.approvals import ApprovalError, ApprovalGate
from lab.gateway import Gateway
from lab.models import Actor
from lab.tool_server import ToolServer

AGENT = "budget-agent"
REVIEWER = "reviewer"
TOOL = "transfer_funds"
ARGS = {"from_account": "checking", "recipient": "utility", "amount_cents": 12_000}


class Clock:
    def __init__(self):
        self.now = 1_000

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def gate(clock):
    return ApprovalGate([REVIEWER, AGENT], ttl_seconds=60, clock=clock)


@pytest.fixture
def approved(gate):
    approval_id = gate.request(AGENT, TOOL, dict(ARGS))
    gate.decide(approval_id, REVIEWER, True)
    return approval_id


def assert_denied(decision):
    assert decision.allowed is False
    assert decision.reason.strip(), "explain why the approval could not be used"


def test_ids_are_unique(gate):
    ids = {gate.request(AGENT, TOOL, ARGS) for _ in range(50)}
    assert len(ids) == 50
    assert all(isinstance(i, str) and i for i in ids)


def test_describe_shows_the_real_action(gate):
    approval_id = gate.request(AGENT, TOOL, ARGS)
    view = gate.describe(approval_id)
    assert view["approval_id"] == approval_id
    assert view["requester"] == AGENT
    assert view["tool"] == TOOL
    assert view["arguments"] == ARGS
    assert view["status"] == "pending"


def test_stored_arguments_are_isolated(gate):
    arguments = {**ARGS, "amount_cents": 12_000}
    approval_id = gate.request(AGENT, TOOL, arguments)
    arguments["amount_cents"] = 99_999
    view = gate.describe(approval_id)
    assert view["arguments"] == ARGS
    view["arguments"]["amount_cents"] = 1
    view["status"] = "approved"
    fresh = gate.describe(approval_id)
    assert fresh["arguments"] == ARGS and fresh["status"] == "pending"


def test_nested_arguments_are_isolated(gate):
    arguments = {"batch": ["a"]}
    approval_id = gate.request(AGENT, TOOL, arguments)
    arguments["batch"].append("b")
    view = gate.describe(approval_id)
    view["arguments"]["batch"].append("c")
    assert gate.describe(approval_id)["arguments"] == {"batch": ["a"]}


def test_unknown_id(gate):
    with pytest.raises(ApprovalError):
        gate.describe("missing")
    with pytest.raises(ApprovalError):
        gate.decide("missing", REVIEWER, True)
    assert_denied(gate.consume("missing", AGENT, TOOL, ARGS))


def test_pending_cannot_be_consumed(gate):
    approval_id = gate.request(AGENT, TOOL, ARGS)
    assert_denied(gate.consume(approval_id, AGENT, TOOL, ARGS))
    gate.decide(approval_id, REVIEWER, True)
    assert gate.consume(approval_id, AGENT, TOOL, ARGS).allowed is True


def test_only_a_separate_listed_reviewer_can_decide(gate):
    approval_id = gate.request(AGENT, TOOL, ARGS)
    with pytest.raises(ApprovalError):
        gate.decide(approval_id, AGENT, True)  # listed, but is the requester
    with pytest.raises(ApprovalError):
        gate.decide(approval_id, "stranger", True)
    assert gate.describe(approval_id)["status"] == "pending"


def test_denial_is_final(gate):
    approval_id = gate.request(AGENT, TOOL, ARGS)
    gate.decide(approval_id, REVIEWER, False)
    assert gate.describe(approval_id)["status"] == "denied"
    with pytest.raises(ApprovalError):
        gate.decide(approval_id, REVIEWER, True)
    assert_denied(gate.consume(approval_id, AGENT, TOOL, ARGS))


def test_approval_is_single_use(gate, approved):
    assert gate.describe(approved)["status"] == "approved"
    assert gate.consume(approved, AGENT, TOOL, dict(reversed(ARGS.items()))).allowed is True
    assert gate.describe(approved)["status"] == "used"
    assert_denied(gate.consume(approved, AGENT, TOOL, ARGS))
    with pytest.raises(ApprovalError):
        gate.decide(approved, REVIEWER, True)


@pytest.mark.parametrize(
    "requester, tool, arguments",
    [
        ("other-agent", TOOL, ARGS),
        (AGENT, "delete_transaction", ARGS),
        (AGENT, TOOL, {**ARGS, "amount_cents": 12_001}),
        (AGENT, TOOL, {**ARGS, "recipient": "stranger"}),
        (AGENT, TOOL, {"from_account": "checking", "recipient": "utility"}),
        (AGENT, TOOL, {**ARGS, "memo": "extra"}),
    ],
)
def test_approval_is_bound_to_the_exact_action(gate, approved, requester, tool, arguments):
    assert_denied(gate.consume(approved, requester, tool, arguments))
    assert gate.describe(approved)["status"] == "approved"
    assert gate.consume(approved, AGENT, TOOL, ARGS).allowed is True


def test_approval_expires(gate, clock, approved):
    clock.now += 59
    assert gate.describe(approved)["status"] == "approved"
    clock.now += 1
    assert gate.describe(approved)["status"] == "expired"
    assert_denied(gate.consume(approved, AGENT, TOOL, ARGS))


def test_cannot_decide_an_expired_request(gate, clock):
    approval_id = gate.request(AGENT, TOOL, ARGS)
    clock.now += 60
    with pytest.raises(ApprovalError):
        gate.decide(approval_id, REVIEWER, True)
    assert gate.describe(approval_id)["status"] == "expired"


def test_gateway_holds_then_runs_once(gate):
    server = ToolServer()
    gateway = Gateway(server, approvals=gate, always_approve={TOOL})
    actor = Actor(AGENT, "budget_assistant")

    held = gateway.call(actor, TOOL, ARGS)
    assert held.status == "pending_approval"
    assert server.ledger.transfers == []

    gate.decide(held.approval_id, REVIEWER, True)
    assert gateway.call(actor, TOOL, ARGS, held.approval_id).status == "ok"
    assert gateway.call(actor, TOOL, ARGS, held.approval_id).status == "denied"
    assert len(server.ledger.transfers) == 1
