"""Verify an audit log from the command line.

    AUDIT_KEY=... python -m lab.verify_audit artifacts/audit.jsonl [expected_head]
"""

from __future__ import annotations

import argparse
import os
import sys

from lab.controls.audit import AuditLog


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a hash-chained audit log.")
    parser.add_argument("path")
    parser.add_argument("expected_head", nargs="?")
    args = parser.parse_args()
    key = os.environ.get("AUDIT_KEY")
    if not key:
        parser.error("set AUDIT_KEY")
    if not os.path.exists(args.path):
        parser.error(f"no such file: {args.path}")
    log = AuditLog(args.path, key.encode())
    result = log.verify(args.expected_head)
    if result.ok:
        print(f"OK  head={log.head()}")
        return 0
    print(f"TAMPERED  index={result.bad_index}  {result.reason}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
