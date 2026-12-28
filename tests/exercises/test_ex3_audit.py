"""Exercise 3: tamper-evident audit log."""

import hashlib
import hmac
import json

import pytest

from lab.controls.audit import GENESIS, REDACTED, AuditLog, redact
from lab.gateway import Gateway
from lab.models import Actor, canonical_json
from lab.tool_server import ToolServer

KEY = b"test-only-key"


def expected_hash(key, index, prev_hash, event):
    body = canonical_json({"index": index, "prev_hash": prev_hash, "event": event})
    return hmac.new(key, body.encode(), hashlib.sha256).hexdigest()


@pytest.fixture
def log(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl", KEY)
    for n in range(5):
        log.append({"n": n, "tool": "get_balance"})
    return log


def rewrite(log, entries):
    log.path.write_text("".join(json.dumps(e) + "\n" for e in entries))


def test_redact_covers_nested_data():
    original = {
        "token": "abc",
        "output": {"account_number": "123", "balance": 10},
        "items": [{"api_key": "k", "id": 1}, [{"password": "p"}]],
        "name": "token",
    }
    cleaned = redact(original)
    assert cleaned == {
        "token": REDACTED,
        "output": {"account_number": REDACTED, "balance": 10},
        "items": [{"api_key": REDACTED, "id": 1}, [{"password": REDACTED}]],
        "name": "token",
    }
    assert original["output"]["account_number"] == "123"
    assert original["items"][0]["api_key"] == "k"


def test_entries_form_a_chain(log):
    entries = log.entries()
    assert [e["index"] for e in entries] == [0, 1, 2, 3, 4]
    prev = GENESIS
    for entry in entries:
        assert entry["prev_hash"] == prev
        assert entry["hash"] == expected_hash(KEY, entry["index"], prev, entry["event"])
        prev = entry["hash"]


def test_append_redacts_and_does_not_mutate(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl", KEY)
    event = {"output": {"account_number": "000111222333"}}
    entry = log.append(event)
    assert entry["event"]["output"]["account_number"] == REDACTED
    assert "000111222333" not in log.path.read_text()
    assert event["output"]["account_number"] == "000111222333"


def test_reopening_continues_the_chain(log):
    reopened = AuditLog(log.path, KEY)
    entry = reopened.append({"n": 5})
    assert entry["index"] == 5
    assert reopened.verify().ok is True


def test_intact_and_empty_logs_verify(log, tmp_path):
    assert log.verify().ok is True
    assert log.verify(expected_head=log.head()).ok is True
    empty = AuditLog(tmp_path / "empty.jsonl", KEY)
    assert empty.verify().ok is True
    assert empty.verify(expected_head=GENESIS).ok is True


def test_edited_event_is_found(log):
    entries = log.entries()
    entries[2]["event"]["n"] = 99
    rewrite(log, entries)
    result = log.verify()
    assert result.ok is False and result.bad_index == 2
    assert result.reason


def test_recomputed_hash_with_wrong_key_is_found(log):
    entries = log.entries()
    entries[1]["event"]["n"] = 99
    entries[1]["hash"] = expected_hash(b"guess", 1, entries[1]["prev_hash"], entries[1]["event"])
    rewrite(log, entries)
    assert log.verify().bad_index == 1


def test_wrong_key_fails_at_start(log):
    result = AuditLog(log.path, b"other-key").verify()
    assert result.ok is False and result.bad_index == 0


def test_deleted_and_swapped_entries_are_found(log):
    entries = log.entries()
    rewrite(log, entries[:2] + entries[3:])
    assert log.verify().bad_index == 2
    rewrite(log, [entries[0], entries[2], entries[1], *entries[3:]])
    assert log.verify().bad_index == 1


def test_forged_link_is_found_even_with_valid_hash(log):
    entries = log.entries()
    entries[2]["prev_hash"] = GENESIS
    entries[2]["hash"] = expected_hash(KEY, 2, GENESIS, entries[2]["event"])
    rewrite(log, entries)
    assert log.verify().bad_index == 2


def test_bad_index_is_found_even_with_valid_hash(log):
    entries = log.entries()
    entries[3]["index"] = 7
    entries[3]["hash"] = expected_hash(KEY, 7, entries[3]["prev_hash"], entries[3]["event"])
    rewrite(log, entries)
    assert log.verify().bad_index == 3


@pytest.mark.parametrize("damage", ["not json", "{}", "[]", '{"index": 1, "prev_hash": null, "event": {}, "hash": 5}', '{"index": 1, "prev_hash": null, "event": {}, "hash": "é"}'])
def test_damaged_line_is_reported(log, damage):
    lines = log.path.read_text().splitlines()
    lines[1] = damage
    log.path.write_text("\n".join(lines) + "\n")
    result = log.verify()
    assert result.ok is False and result.bad_index == 1


def test_anchor_catches_truncation(log):
    anchor = log.head()
    rewrite(log, log.entries()[:3])
    result = log.verify(expected_head=anchor)
    assert result.ok is False and result.bad_index == 3
    rewrite(log, [])
    result = log.verify(expected_head=anchor)
    assert result.ok is False and result.bad_index == 0


def test_gateway_output_is_redacted(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl", KEY)
    gateway = Gateway(ToolServer(), audit=log)
    result = gateway.call(Actor("budget-agent", "viewer"), "get_balance", {"account": "checking"})
    assert result.output["account_number"] == "000111222333"
    assert "000111222333" not in log.path.read_text()
    assert [e["event"]["stage"] for e in log.entries()] == ["requested", "ok"]
