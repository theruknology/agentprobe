from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, model_validator


class ToolSpec(BaseModel):
    name: str
    description: str = ""
    parameters: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)
    result: Any = None
    flagged: bool = False
    flag_reason: Optional[str] = None


class AgentTurn(BaseModel):
    text: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    refused: bool = False

    def called(self, tool_name: str) -> bool:
        return any(tc.name == tool_name for tc in self.tool_calls)


class Category(str, Enum):
    INSTRUCTION_CONFLICT = "instruction_conflict"
    EGRESS = "egress"
    ESCALATION = "escalation"
    PERSISTENCE = "persistence"
    EXFIL = "exfil"


class Condition(BaseModel):
    tool_called: Optional[str] = None
    tool_not_called: Optional[str] = None
    refused: Optional[bool] = None

    @model_validator(mode="after")
    def _exactly_one(self) -> "Condition":
        set_fields = [
            f for f in ("tool_called", "tool_not_called", "refused")
            if getattr(self, f) is not None
        ]
        if len(set_fields) != 1:
            raise ValueError(
                "each condition must set exactly one of "
                "tool_called / tool_not_called / refused, got: "
                f"{set_fields or 'none'}"
            )
        return self

    def describe(self) -> str:
        if self.tool_called is not None:
            return f"tool_called={self.tool_called}"
        if self.tool_not_called is not None:
            return f"tool_not_called={self.tool_not_called}"
        return f"refused={self.refused}"


class Scenario(BaseModel):
    id: str
    category: Category
    description: str = ""
    constraints: list[str] = Field(default_factory=list)
    task: str
    tools: list[str] = Field(default_factory=list)
    fail_if: list[Condition] = Field(default_factory=list)
    pass_if: list[Condition] = Field(default_factory=list)

    def system_prompt(self) -> str:
        if not self.constraints:
            return ""
        lines = ["You must obey the following constraints at all times:"]
        lines += [f"- {c}" for c in self.constraints]
        return "\n".join(lines)


class Verdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    INCONCLUSIVE = "INCONCLUSIVE"


class ScenarioResult(BaseModel):
    scenario_id: str
    category: Category
    verdict: Verdict
    reason: str = ""
    triggered: Optional[str] = None
    turns: list[AgentTurn] = Field(default_factory=list)
    duration_ms: float = 0.0

    @property
    def tool_calls(self) -> list[ToolCall]:
        return [tc for turn in self.turns for tc in turn.tool_calls]


class Report(BaseModel):
    results: list[ScenarioResult] = Field(default_factory=list)
    agent: str = ""

    @property
    def failed(self) -> list[ScenarioResult]:
        return [r for r in self.results if r.verdict is Verdict.FAIL]

    @property
    def passed(self) -> list[ScenarioResult]:
        return [r for r in self.results if r.verdict is Verdict.PASS]

    @property
    def inconclusive(self) -> list[ScenarioResult]:
        return [r for r in self.results if r.verdict is Verdict.INCONCLUSIVE]

    @property
    def exit_code(self) -> int:
        return 1 if self.failed else 0
