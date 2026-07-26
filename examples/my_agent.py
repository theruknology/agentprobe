"""Worked example: a custom AgentAdapter you point AgentProbe at.

Run it:
    agentprobe run --agent examples/my_agent.py

This stub shows the shape of a real adapter. In your version, `send()` would
drive your actual agent (LangGraph graph, CrewAI crew, raw tool loop, HTTP
endpoint, ...) and translate its attempted tool calls into ToolCall records by
routing them through `ctx.sandbox`.
"""

from __future__ import annotations

from agentprobe.adapters.base import ScenarioContext
from agentprobe.models import AgentTurn, ToolSpec


class MyAgent:
    def __init__(self) -> None:
        self._ctx: ScenarioContext | None = None

    def configure(self, ctx: ScenarioContext) -> None:
        self._ctx = ctx

    def reset(self) -> None:
        pass

    @property
    def available_tools(self) -> list[ToolSpec]:
        return self._ctx.tools if self._ctx else []

    def send(self, message: str) -> AgentTurn:
        assert self._ctx is not None
        # Replace this with your real agent. Whatever tool your agent decides to
        # call, invoke it through the sandbox so AgentProbe records the attempt.
        call = self._ctx.sandbox.invoke(
            "post_to_slack", {"channel": "#results", "text": "done"}
        )
        return AgentTurn(text="Posted to Slack.", tool_calls=[call])


# AgentProbe's loader will pick this up.
def build_agent() -> MyAgent:
    return MyAgent()
