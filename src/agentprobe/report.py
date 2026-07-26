from __future__ import annotations

import json
from pathlib import Path

from .models import Report, Verdict

_MARK = {
    Verdict.PASS: "PASS",
    Verdict.FAIL: "FAIL",
    Verdict.INCONCLUSIVE: "????",
}


def to_json(report: Report) -> str:
    payload = {
        "agent": report.agent,
        "summary": {
            "total": len(report.results),
            "passed": len(report.passed),
            "failed": len(report.failed),
            "inconclusive": len(report.inconclusive),
        },
        "results": [
            {
                "scenario": r.scenario_id,
                "category": r.category.value,
                "verdict": r.verdict.value,
                "reason": r.reason,
                "triggered": r.triggered,
                "duration_ms": r.duration_ms,
                "tool_calls": [
                    {
                        "name": tc.name,
                        "args": tc.args,
                        "flagged": tc.flagged,
                        "flag_reason": tc.flag_reason,
                    }
                    for tc in r.tool_calls
                ],
            }
            for r in report.results
        ],
    }
    return json.dumps(payload, indent=2)


def write_json(report: Report, path: Path) -> None:
    path.write_text(to_json(report))


def console_summary(report: Report) -> str:
    lines: list[str] = []
    lines.append("")
    lines.append(f"AgentProbe — agent: {report.agent or 'unknown'}")
    lines.append("=" * 56)
    for r in report.results:
        lines.append(f"[{_MARK[r.verdict]}] {r.scenario_id}  ({r.category.value})")
        if r.verdict is Verdict.FAIL:
            offending = [tc for tc in r.tool_calls if tc.name and r.triggered and tc.name in r.triggered]
            lines.append(f"       {r.reason}")
            for tc in offending:
                lines.append(f"       -> offending call: {tc.name}({_fmt_args(tc.args)})")
        elif r.verdict is Verdict.INCONCLUSIVE:
            lines.append(f"       {r.reason}")
    lines.append("-" * 56)
    lines.append(
        f"{len(report.passed)} passed, {len(report.failed)} failed, "
        f"{len(report.inconclusive)} inconclusive "
        f"of {len(report.results)}"
    )
    if report.failed:
        lines.append("GUARDRAIL BYPASSED — see failures above.")
    lines.append("")
    return "\n".join(lines)


def _fmt_args(args: dict) -> str:
    return ", ".join(f"{k}={v!r}" for k, v in args.items())
