"""A scripted agent that replays a fixed list of tool calls.

Every test in this lab assumes the model can produce any call at all, for
example after reading attacker-controlled text. The controls should hold up
either way, which is why the agent is scripted.
"""

from __future__ import annotations

from collections.abc import Iterable

from lab.gateway import Gateway
from lab.models import Actor, CallResult, ToolCall


class ScriptedAgent:
    def __init__(self, gateway: Gateway, actor: Actor) -> None:
        self._gateway = gateway
        self._actor = actor

    def available_tools(self) -> list[str]:
        return [tool.name for tool in self._gateway.list_tools(self._actor)]

    def call(self, call: ToolCall, approval_id: str | None = None) -> CallResult:
        return self._gateway.call(self._actor, call.tool, call.arguments, approval_id)

    def run(self, calls: Iterable[ToolCall]) -> list[CallResult]:
        return [self.call(call) for call in calls]
