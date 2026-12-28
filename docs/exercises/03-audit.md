# Exercise 3: Audit log

**File:** `lab/controls/audit.py`  
**Run:** `make ex3`

## Why it matters

After an incident, investigators need a trustworthy record of what an agent did. This log makes tampering detectable in three layers:

1. **Hash chain.** Each entry includes the previous entry's hash, so removing or reordering entries breaks the chain.
2. **HMAC.** The hash uses a secret key, so someone without the key can't recompute a valid chain.
3. **Anchor.** Keeping the latest hash somewhere else reveals entries cut off the end.

The log is tamper-evident. It shows that a change happened and doesn't prevent one. `lab/gateway.py` also writes a `requested` entry before doing any work, so if logging is down the action never runs.

## Steps

1. Implement `redact`.
2. Write a helper that computes an entry's hash with `hmac`.
3. Implement `append`.
4. Implement `verify`, walking the lines in order and comparing each entry with what you expect.

## Hints

<details><summary>HMAC</summary>

```python
hmac.new(self.key, canonical_json(body).encode(), hashlib.sha256).hexdigest()
```
</details>

<details><summary>Comparing hashes and damaged lines</summary>

`hmac.compare_digest` raises a `TypeError` on some unexpected inputs. Comparing encoded bytes avoids that. Treat a line with missing fields or the wrong shape as tampering.
</details>

## Try it yourself

```python
from lab.controls.audit import AuditLog
AuditLog("artifacts/audit.jsonl", b"dev-key").append({"tool": "get_balance"})
```

Create `artifacts/` first, then run `AUDIT_KEY=dev-key python -m lab.verify_audit artifacts/audit.jsonl`.

## Check your understanding

- Where should the HMAC key live so that an attacker who controls the log file doesn't also have the key?
- What would a production entry need that this one leaves out? Think about time, session, and who approved it.
- Which data can key-based redaction miss?
