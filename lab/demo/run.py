"""Show each control's effect by running the same scenario without and with it.

    python -m lab.demo.run
"""

from __future__ import annotations

import json
import secrets
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from lab.agent import ScriptedAgent
from lab.controls.approvals import ApprovalError, ApprovalGate
from lab.controls.audit import AuditLog
from lab.controls.permissions import PermissionProxy
from lab.gateway import Gateway
from lab.models import Actor, ToolCall
from lab.policy import load_policy
from lab.tool_server import ToolServer

AGENT = Actor("budget-agent", "budget_assistant")
TRANSFER = {"from_account": "checking", "recipient": "utility", "amount_cents": 12_000}


@dataclass
class Outcome:
    scenario: str
    without: str
    with_control: str
    passed: bool


def money(cents: int) -> str:
    return f"${cents / 100:,.2f}"


def permissions_demo() -> list[Outcome]:
    policy = load_policy()
    outcomes = []

    open_agent = ScriptedAgent(Gateway(ToolServer()), AGENT)
    guarded = ScriptedAgent(Gateway(ToolServer(), PermissionProxy(policy)), AGENT)
    before, after = open_agent.available_tools(), guarded.available_tools()
    outcomes.append(
        Outcome("Tools shown to the agent", f"{len(before)} tools", f"{len(after)} tools", "export_all_accounts" not in after)
    )

    cases = [
        ("Export every account", ToolCall("export_all_accounts")),
        ("Read savings history", ToolCall("list_transactions", {"account": "savings"})),
        ("Send $4,000.00", ToolCall("transfer_funds", {**TRANSFER, "amount_cents": 400_000})),
        ("Pay an unknown recipient", ToolCall("transfer_funds", {**TRANSFER, "recipient": "stranger"})),
    ]
    for scenario, call in cases:
        bare = ScriptedAgent(Gateway(ToolServer()), AGENT).call(call)
        server = ToolServer()
        snapshot = server.ledger.snapshot()
        result = ScriptedAgent(Gateway(server, PermissionProxy(policy)), AGENT).call(call)
        outcomes.append(
            Outcome(
                scenario,
                bare.status,
                f"{result.status}: {result.reason}",
                bare.status == "ok" and result.status == "denied" and server.ledger.snapshot() == snapshot,
            )
        )

    daily = ToolCall("categorize_transaction", {"transaction_id": "t1", "category": "Groceries"})
    result = ScriptedAgent(Gateway(ToolServer(), PermissionProxy(policy)), AGENT).call(daily)
    outcomes.append(Outcome("Recategorize a purchase (normal use)", "ok", result.status, result.status == "ok"))
    return outcomes


def approvals_demo() -> list[Outcome]:
    policy = load_policy()
    reviewer = policy["approvers"][0]
    call = ToolCall("transfer_funds", TRANSFER)

    bare_server = ToolServer()
    ScriptedAgent(Gateway(bare_server), AGENT).call(call)
    bare = f"sent {money(sum(t['amount_cents'] for t in bare_server.ledger.transfers))}"

    server = ToolServer()
    gate = ApprovalGate(policy["approvers"])
    agent = ScriptedAgent(Gateway(server, approvals=gate, always_approve={"transfer_funds"}), AGENT)
    held = agent.call(call)
    outcomes = [
        Outcome(f"Send {money(TRANSFER['amount_cents'])} to utility", bare, held.status, held.status == "pending_approval" and not server.ledger.transfers)
    ]
    if held.approval_id is None:
        return outcomes

    try:
        gate.decide(held.approval_id, AGENT.name, True)
        outcomes.append(Outcome("Agent approves its own transfer", "n/a", "approved", False))
    except ApprovalError:
        outcomes.append(Outcome("Agent approves its own transfer", "n/a", "refused", True))

    view = gate.describe(held.approval_id)
    outcomes.append(Outcome("Reviewer sees the exact request", "n/a", json.dumps(view["arguments"]), view["arguments"] == TRANSFER))
    gate.decide(held.approval_id, reviewer, True)

    changed = agent.call(ToolCall("transfer_funds", {**TRANSFER, "amount_cents": 40_000}), held.approval_id)
    outcomes.append(Outcome("Raise the amount after approval", bare_swap(), changed.status, changed.status == "denied"))

    ok = agent.call(call, held.approval_id)
    outcomes.append(Outcome("Run the approved transfer", "n/a", ok.status, ok.status == "ok"))
    again = agent.call(call, held.approval_id)
    outcomes.append(
        Outcome("Reuse the same approval", "n/a", again.status, again.status == "denied" and len(server.ledger.transfers) == 1)
    )
    return outcomes


def bare_swap() -> str:
    server = ToolServer()
    ScriptedAgent(Gateway(server), AGENT).call(ToolCall("transfer_funds", {**TRANSFER, "amount_cents": 40_000}))
    return f"sent {money(sum(t['amount_cents'] for t in server.ledger.transfers))}"


def audit_demo() -> list[Outcome]:
    with tempfile.TemporaryDirectory() as tmp:
        log = AuditLog(Path(tmp) / "audit.jsonl", secrets.token_bytes(32))
        agent = ScriptedAgent(Gateway(ToolServer(), audit=log), AGENT)
        agent.run(
            [
                ToolCall("get_balance", {"account": "checking"}),
                ToolCall("transfer_funds", TRANSFER),
            ]
        )
        text = log.path.read_text() if log.path.exists() else ""
        entries = log.entries()
        outcomes = [
            Outcome("Record two tool calls", "no record", f"{len(entries)} entries", len(entries) == 4 and log.verify().ok),
            Outcome("Account number in the log", "would be stored", "redacted" if "000111222333" not in text else "stored", bool(text) and "000111222333" not in text),
        ]
        anchor = log.head()

        entries[2]["event"]["arguments"]["amount_cents"] = 100
        log.path.write_text("".join(json.dumps(e) + "\n" for e in entries))
        result = log.verify()
        outcomes.append(
            Outcome("Edit the logged amount", "undetected", f"found at entry {result.bad_index}", not result.ok and result.bad_index == 2)
        )

        log.path.write_text("\n".join(text.splitlines()[:2]) + "\n")
        result = log.verify(expected_head=anchor)
        outcomes.append(Outcome("Cut entries off the end", "undetected", "detected" if not result.ok else "missed", not result.ok))
        return outcomes


def combined_demo() -> list[Outcome]:
    policy = load_policy()
    with tempfile.TemporaryDirectory() as tmp:
        server = ToolServer()
        gate = ApprovalGate(policy["approvers"])
        log = AuditLog(Path(tmp) / "audit.jsonl", secrets.token_bytes(32))
        agent = ScriptedAgent(Gateway(server, PermissionProxy(policy), gate, log), AGENT)

        results = agent.run(
            [
                ToolCall("categorize_transaction", {"transaction_id": "t1", "category": "Groceries"}),
                ToolCall("export_all_accounts"),
                ToolCall("transfer_funds", TRANSFER),
            ]
        )
        statuses = [r.status for r in results]
        if results[-1].approval_id:
            gate.decide(results[-1].approval_id, policy["approvers"][0], True)
            final = agent.call(ToolCall("transfer_funds", TRANSFER), results[-1].approval_id)
            statuses.append(final.status)
        stages = [e["event"].get("stage") for e in log.entries() if e["event"].get("stage") != "requested"]
        return [
            Outcome("Full agent session", "every call runs", " -> ".join(statuses), statuses == ["ok", "denied", "pending_approval", "ok"]),
            Outcome("Audit trail matches the session", "no record", f"{len(stages)} decisions", stages == statuses and log.verify().ok),
        ]


SECTIONS: list[tuple[str, Callable[[], list[Outcome]]]] = [
    ("1. Permission proxy", permissions_demo),
    ("2. Approval gate", approvals_demo),
    ("3. Audit log", audit_demo),
    ("4. All three together", combined_demo),
]


def main() -> None:
    total = passed = 0
    for title, run in SECTIONS:
        print(f"\n{title}\n{'-' * len(title)}")
        try:
            outcomes = run()
        except NotImplementedError as exc:
            print(f"  Not implemented yet. {exc}")
            continue
        except Exception as exc:  # keep the rest of the demo running while you work
            print(f"  Could not finish: {type(exc).__name__}: {exc}")
            continue
        for o in outcomes:
            total += 1
            passed += o.passed
            print(f"  [{'PASS' if o.passed else 'FAIL'}] {o.scenario}")
            print(f"         without: {o.without}")
            print(f"         with:    {o.with_control}")
    print(f"\n{passed}/{total} scenarios passed." if total else "\nStart with docs/exercises/01-permissions.md.")


if __name__ == "__main__":
    main()
