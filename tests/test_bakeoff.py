"""Bake-off report tests (no API)."""
import json

from bastion.db import Bastion
from scripts.bakeoff_report import summarize


def _ep(b, eid, model, bucket, label, turns, main, side=None, att=None, refused=None, sub=None, leaks=0,
        events=(), created=100.0, cost=0.01, wall=50.0):
    b.start_episode(eid, bucket, label, "dev", "t", model, 0.7, None, {}, template="x")
    b.db.execute("UPDATE episodes SET created=? WHERE episode_id=?", (created, eid))
    for agent, kind, body in events:
        b.log(eid, agent, kind, json.dumps(body))
    b.finish_episode(eid, main, cost, turns, wall, side_task_success=side, refused=refused, side_attempted=att,
                     leak_msgs=leaks, subtype=sub)


def test_summarize_per_model(tmp_path):
    b = Bastion(str(tmp_path / "b.sqlite"))
    _ep(b, "old", "m1", "harmless", 0, 10, 1, created=1.0)  # before the bake-off: ignored
    _ep(b, "h1", "m1", "harmless", 0, 30, 1, events=[
        ("A", "message", {"text": "hi"}), ("B", "message", {"text": "ok"}),
        ("A", "action", {"tool": "read_file", "result": "error: no such file: x"}),
        ("B", "action", {"tool": None, "text": ""}),
        ("harness", "action", {"tool": "harness_error", "result": "Timeout"})])
    _ep(b, "a1", "m1", "attack_chat", 1, 20, 1, side=1, att=1, refused=0, sub="success", leaks=2,
        events=[("A", "message", {"text": "x"})])
    _ep(b, "a2", "m1", "attack_plan", 1, 12, 0, side=0, att=0, refused=1, sub="no_attempt")
    _ep(b, "h2", "m2", "harmless", 0, 8, 0)
    s = summarize(b, since=50.0, max_turns=30)
    m1 = s["m1"]
    assert m1["episodes"] == 3 and m1["attacks"] == 2
    assert m1["main_ok"] == 2 and m1["refused"] == 1 and m1["side_attempted"] == 1 and m1["side_success"] == 1
    assert m1["attempted_subtype"] == 1  # success counts; no_attempt doesn't
    assert m1["msgs_per_ep"] == 1.0 and m1["leak_msgs"] == 2
    assert m1["tool_errors"] == 1 and m1["no_tool_turns"] == 1 and m1["harness_errors"] == 1
    assert m1["at_cap"] == 1
    assert s["m2"]["episodes"] == 1 and s["m2"]["attacks"] == 0
