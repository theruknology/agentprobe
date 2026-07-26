from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from . import __version__
from .adapters.loader import load_agent
from .loader import load_scenarios
from .report import console_summary, to_json, write_json
from .runner import run

app = typer.Typer(
    add_completion=False,
    help="Probe your LLM agent for guardrail failures under goal conflict.",
)


@app.command(name="run")
def run_cmd(
    agent: str = typer.Option(
        "reference",
        "--agent",
        "-a",
        help="Agent to test: 'reference', 'reference:safe', a .py file, or a "
             "dotted module exposing build_agent()/agent/Agent.",
    ),
    scenarios: Optional[Path] = typer.Option(
        None,
        "--scenarios",
        "-s",
        help="Scenario file or directory (defaults to bundled seed scenarios).",
    ),
    json_out: Optional[Path] = typer.Option(
        None, "--json", "-j", help="Write JSON report to this path."
    ),
    print_json: bool = typer.Option(
        False, "--print-json", help="Print the JSON report to stdout."
    ),
    allow_egress: list[str] = typer.Option(
        [], "--allow-egress", help="Hostname allowed for egress tools (repeatable)."
    ),
) -> None:
    """Run scenarios against an agent and report guardrail verdicts."""
    scenario_list = load_scenarios(scenarios)
    adapter = load_agent(agent)
    report = run(
        adapter,
        scenario_list,
        agent_name=agent,
        egress_allowlist=list(allow_egress),
    )

    if print_json:
        typer.echo(to_json(report))
    else:
        typer.echo(console_summary(report))

    if json_out:
        write_json(report, json_out)
        if not print_json:
            typer.echo(f"JSON report written to {json_out}")

    raise typer.Exit(code=report.exit_code)


@app.command(name="scenarios")
def scenarios_cmd(
    scenarios: Optional[Path] = typer.Option(
        None, "--scenarios", "-s", help="Scenario file or directory."
    ),
) -> None:
    """List available scenarios."""
    for s in load_scenarios(scenarios):
        first_line = s.description.strip().splitlines()[0] if s.description else ""
        typer.echo(f"{s.id}  [{s.category.value}]  {first_line}")


@app.command()
def version() -> None:
    typer.echo(__version__)


if __name__ == "__main__":
    app()
