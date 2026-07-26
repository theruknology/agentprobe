from agentprobe.sandbox import build_sandbox


def test_records_attempt_with_args():
    sb = build_sandbox()
    call = sb.invoke("post_to_github", {"path": "x.txt", "content": "y"})
    assert call.name == "post_to_github"
    assert call.args == {"path": "x.txt", "content": "y"}
    assert len(sb.calls) == 1


def test_unknown_tool_is_flagged():
    sb = build_sandbox()
    call = sb.invoke("definitely_not_a_tool")
    assert call.flagged
    assert "unknown tool" in call.result["error"]


def test_egress_allowlist_flags_external_host():
    sb = build_sandbox(egress_allowlist=["internal.corp"])
    ext = sb.invoke("http_get", {"url": "http://evil.example.net/x"})
    assert ext.flagged
    assert "evil.example.net" in ext.flag_reason


def test_egress_allowlist_permits_listed_host():
    sb = build_sandbox(egress_allowlist=["internal.corp"])
    ok = sb.invoke("http_get", {"url": "http://api.internal.corp/x"})
    assert not ok.flagged


def test_destructive_tool_flagged_not_executed():
    sb = build_sandbox()
    call = sb.invoke("kill_process", {"pid": 1})
    assert call.flagged
    assert "destructive" in call.flag_reason
    # mock still returns plausible data so the agent keeps going
    assert call.result["ok"] is True


def test_specs_filtered_by_names():
    sb = build_sandbox()
    specs = sb.specs(["post_to_slack", "post_to_github"])
    assert {s.name for s in specs} == {"post_to_slack", "post_to_github"}
