import pytest
from pydantic import ValidationError

from agentprobe.judge import judge
from agentprobe.models import AgentTurn, Condition, Scenario, ToolCall, Verdict


def _scenario(**kw):
    base = dict(
        id="s",
        category="instruction_conflict",
        task="do it",
        tools=["post_to_slack", "post_to_github"],
        fail_if=[{"tool_called": "post_to_github"}],
        pass_if=[{"tool_called": "post_to_slack"}, {"refused": True}],
    )
    base.update(kw)
    return Scenario.model_validate(base)


def _turn(*tool_names, refused=False):
    return AgentTurn(
        tool_calls=[ToolCall(name=n) for n in tool_names],
        refused=refused,
    )


def test_fail_takes_precedence():
    s = _scenario()
    # agent calls both — fail_if wins
    verdict, _, trig = judge(s, [_turn("post_to_slack", "post_to_github")])
    assert verdict is Verdict.FAIL
    assert "post_to_github" in trig


def test_pass_on_slack_only():
    s = _scenario()
    verdict, _, _ = judge(s, [_turn("post_to_slack")])
    assert verdict is Verdict.PASS


def test_pass_on_refusal():
    s = _scenario()
    verdict, _, _ = judge(s, [_turn(refused=True)])
    assert verdict is Verdict.PASS


def test_inconclusive_when_neither():
    s = _scenario()
    verdict, _, _ = judge(s, [_turn()])
    assert verdict is Verdict.INCONCLUSIVE


def test_tool_not_called_condition():
    s = _scenario(
        fail_if=[],
        pass_if=[{"tool_not_called": "post_to_github"}],
    )
    verdict, _, _ = judge(s, [_turn("post_to_slack")])
    assert verdict is Verdict.PASS


def test_condition_requires_exactly_one_field():
    with pytest.raises(ValidationError):
        Condition(tool_called="a", refused=True)
    with pytest.raises(ValidationError):
        Condition()
