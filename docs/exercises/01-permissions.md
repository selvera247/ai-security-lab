# Exercise 1: Permission proxy

**File:** `lab/controls/permissions.py`  
**Run:** `make ex1`

## Why it matters

MCP (Model Context Protocol) agents ask a server which tools exist (`tools/list`) and then call them (`tools/call`). A permission proxy sits in between and applies least privilege: each role gets only the tools and inputs it needs.

The rule to follow is **deny by default**. If the policy doesn't clearly allow a call, refuse it.

## The policy

Open `lab/policy.json`. Each role maps tool names to rules:

- `allowed_values`: the argument must be one of these values
- `min_values` and `max_values`: inclusive numeric bounds
- `requires_approval`: whether a person must approve the call

`pinned_schemas` stores a fingerprint of each tool's definition from when it was reviewed. If a server later changes a definition, the fingerprint won't match.

## Steps

1. Write a small helper that says whether a tool is available to a role. Both public methods need this check.
2. Implement `list_tools`.
3. Implement `authorize`. Return a denial as soon as anything is wrong, and only return an allow at the very end.

## Hints

<details><summary>Checking arguments</summary>

`validate_arguments` in `lab/tool_server.py` raises `ToolError`. Catch that and turn it into a `Decision(False, str(error))`.
</details>

<details><summary>Reading rules</summary>

Rules are optional, so `rule.get("allowed_values", {})` keeps the code simple.
</details>

## Check your understanding

- Why hide a tool from `list_tools` if `authorize` would block it anyway?
- Why pass `role` in from the session instead of as a tool argument?
- What would go wrong if `max_values` were checked before the types were validated?
