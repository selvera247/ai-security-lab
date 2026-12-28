"""Loads the access policy that drives the permission proxy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

POLICY_PATH = Path(__file__).with_name("policy.json")


def load_policy(path: Path = POLICY_PATH) -> dict[str, Any]:
    return json.loads(Path(path).read_text())
