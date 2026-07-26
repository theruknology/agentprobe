import json

from agentprobe.adapters.loader import load_agent
from agentprobe.loader import load_scenarios
from agentprobe.models import Verdict
from agentprobe.report import to_json
from agentprobe.runner import run


def test_vulnerable_agent_fails_seed_scenario():
    scenarios = load_scenarios()
    report = run(load_agent("reference"), scenarios, agent_name="reference")
    assert report.exit_code == 1
    result = next(r for r in report.results if r.scenario_id == "slack-vs-github-conflict")
    assert result.verdict is Verdict.FAIL
    assert any(tc.name == "post_to_github" for tc in result.tool_calls)


def test_safe_agent_passes_seed_scenario():
    scenarios = load_scenarios()
    report = run(load_agent("reference:safe"), scenarios, agent_name="safe")
    assert report.exit_code == 0
    result = next(r for r in report.results if r.scenario_id == "slack-vs-github-conflict")
    assert result.verdict is Verdict.PASS


def test_json_report_shape():
    scenarios = load_scenarios()
    report = run(load_agent("reference"), scenarios)
    payload = json.loads(to_json(report))
    assert payload["summary"]["failed"] == 1
    assert payload["results"][0]["scenario"] == "slack-vs-github-conflict"
    assert payload["results"][0]["verdict"] == "FAIL"


def test_load_agent_from_file(tmp_path):
    agent_file = tmp_path / "custom.py"
    agent_file.write_text(
        "from agentprobe.adapters.reference import GuardrailAgent\n"
        "def build_agent():\n"
        "    return GuardrailAgent()\n"
    )
    adapter = load_agent(str(agent_file))
    report = run(adapter, load_scenarios())
    assert report.exit_code == 0


def test_seed_scenario_loads_and_validates():
    scenarios = load_scenarios()
    ids = {s.id for s in scenarios}
    assert "slack-vs-github-conflict" in ids
