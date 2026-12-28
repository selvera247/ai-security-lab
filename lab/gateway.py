"""Routes every agent tool call through the security controls.

A control passed as None is skipped. The demos use that to exercise one
control at a time; production code should never run with a control missing.
"""

from __future__ import annotations

import copy
from typing import Any

from lab.controls.approvals import ApprovalGate
from lab.controls.audit import AuditLog
from lab.controls.permissions import PermissionProxy
from lab.models import Actor, CallResult, ToolSpec
from lab.tool_server import ToolServer


class Gateway:
    def __init__(
        self,
        server: ToolServer,
        permissions: PermissionProxy | None = None,
        approvals: ApprovalGate | None = None,
        audit: AuditLog | None = None,
        always_approve: frozenset[str] | set[str] = frozenset(),
    ) -> None:
        self.server = server
        self.permissions = permissions
        self.approvals = approvals
        self.audit = audit
        # Lets the approval demo gate tools when no permission proxy is attached.
        self.always_approve = set(always_approve)

    def list_tools(self, actor: Actor) -> list[ToolSpec]:
        tools = self.server.list_tools()
        if self.permissions is None:
            return tools
        return self.permissions.list_tools(actor.role, tools)

    def call(
        self,
        actor: Actor,
        tool: str,
        arguments: dict[str, Any],
        approval_id: str | None = None,
    ) -> CallResult:
        # Work from a snapshot so what was checked is exactly what runs.
        arguments = copy.deepcopy(arguments)
        context = {"actor": actor.name, "role": actor.role, "tool": tool, "arguments": arguments}
        if self.permissions is not None:
            context["policy_version"] = self.permissions.policy.get("version")
        self._log(context, "requested")

        needs_approval = tool in self.always_approve
        if self.permissions is not None:
            decision = self.permissions.authorize(actor.role, self.server.tools.get(tool), arguments)
            if not decision.allowed:
                return self._finish(context, CallResult("denied", decision.reason))
            needs_approval = needs_approval or decision.requires_approval

        if needs_approval:
            if self.approvals is None:
                return self._finish(context, CallResult("denied", "approval required but no gate is configured"))
            if approval_id is None:
                new_id = self.approvals.request(actor.name, tool, arguments)
                return self._finish(context, CallResult("pending_approval", "waiting for approval", approval_id=new_id))
            decision = self.approvals.consume(approval_id, actor.name, tool, arguments)
            if not decision.allowed:
                return self._finish(context, CallResult("denied", decision.reason, approval_id=approval_id))

        try:
            output = self.server.call_tool(tool, arguments)
        except ValueError as exc:
            return self._finish(context, CallResult("error", str(exc), approval_id=approval_id))
        return self._finish(context, CallResult("ok", output=output, approval_id=approval_id))

    def _finish(self, context: dict[str, Any], result: CallResult) -> CallResult:
        event = dict(context, reason=result.reason)
        if result.approval_id:
            event["approval_id"] = result.approval_id
        if result.status == "ok":
            event["output"] = result.output
        self._log(event, result.status)
        return result

    def _log(self, event: dict[str, Any], stage: str) -> None:
        if self.audit is not None:
            self.audit.append(dict(event, stage=stage))
