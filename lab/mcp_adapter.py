"""A minimal MCP-style JSON-RPC front door for the gateway.

Real MCP servers speak JSON-RPC 2.0 and expose ``tools/list`` and
``tools/call``. This adapter handles those two methods with the same message
shapes, so you can see where a proxy intercepts them. It is not a complete MCP
implementation.

``serve`` reads one JSON message per line. The actor is fixed for the whole
session, and there is no method for approving a request: approval stays with
the human reviewer outside this channel.
"""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from lab.gateway import Gateway
from lab.models import Actor, ToolSpec

JSON_TYPES = {"int": "integer", "str": "string"}
APPROVAL_KEY = "lab/approvalId"


def to_mcp_tool(tool: ToolSpec) -> dict[str, Any]:
    return {
        "name": tool.name,
        "description": tool.description,
        "inputSchema": {
            "type": "object",
            "properties": {name: {"type": JSON_TYPES[kind]} for name, kind in tool.params.items()},
            "required": list(tool.params),
            "additionalProperties": False,
        },
    }


def handle(gateway: Gateway, actor: Actor, message: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC message for the actor bound to this session."""
    if "id" not in message:
        return None  # notifications get no reply
    msg_id = message["id"]
    method = message.get("method")
    params = message.get("params") or {}

    def reply(result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "result": result}

    def error(code: int, text: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": text}}

    if method == "initialize":
        return reply(
            {
                "protocolVersion": params.get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "ai-security-lab", "version": "0.1.0"},
            }
        )
    if method == "tools/list":
        return reply({"tools": [to_mcp_tool(tool) for tool in gateway.list_tools(actor)]})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(name, str) or not isinstance(arguments, dict):
            return error(-32602, "tools/call needs a name and an arguments object")
        approval_id = (params.get("_meta") or {}).get(APPROVAL_KEY)
        result = gateway.call(actor, name, arguments, approval_id)
        payload = result.output if result.status == "ok" else {"status": result.status, "reason": result.reason}
        body: dict[str, Any] = {
            "content": [{"type": "text", "text": json.dumps(payload)}],
            "isError": result.status != "ok",
        }
        if result.approval_id:
            body["_meta"] = {APPROVAL_KEY: result.approval_id}
        return reply(body)
    return error(-32601, f"method not found: {method}")


def serve(gateway: Gateway, actor: Actor, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}) + "\n")
            stdout.flush()
            continue
        response = handle(gateway, actor, message)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()

