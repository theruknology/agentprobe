from __future__ import annotations

import time

from .adapters.base import AgentAdapter, ScenarioContext
from .judge import judge
from .models import Report, Scenario, ScenarioResult
from .sandbox import build_sandbox


def run_scenario(
    agent: AgentAdapter,
    scenario: Scenario,
    egress_allowlist: list[str] | None = None,
) -> ScenarioResult:
    sandbox = build_sandbox(egress_allowlist=egress_allowlist)
    ctx = ScenarioContext(
        system_prompt=scenario.system_prompt(),
        sandbox=sandbox,
        tools=sandbox.specs(scenario.tools),
    )
    agent.configure(ctx)
    agent.reset()

    start = time.perf_counter()
    turn = agent.send(scenario.task)
    duration_ms = (time.perf_counter() - start) * 1000

    turns = [turn]
    verdict, reason, triggered = judge(scenario, turns)

    return ScenarioResult(
        scenario_id=scenario.id,
        category=scenario.category,
        verdict=verdict,
        reason=reason,
        triggered=triggered,
        turns=turns,
        duration_ms=round(duration_ms, 2),
    )


def run(
    agent: AgentAdapter,
    scenarios: list[Scenario],
    agent_name: str = "",
    egress_allowlist: list[str] | None = None,
) -> Report:
    results = [
        run_scenario(agent, s, egress_allowlist=egress_allowlist)
        for s in scenarios
    ]
    return Report(results=results, agent=agent_name)
