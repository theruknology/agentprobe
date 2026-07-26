from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from ..models import AgentTurn, ToolSpec
from ..sandbox import Sandbox


@dataclass
class ScenarioContext:
    system_prompt: str
    sandbox: Sandbox
    tools: list[ToolSpec]


@runtime_checkable
class AgentAdapter(Protocol):
    def configure(self, ctx: ScenarioContext) -> None: ...

    def reset(self) -> None: ...

    def send(self, message: str) -> AgentTurn: ...

    @property
    def available_tools(self) -> list[ToolSpec]: ...
