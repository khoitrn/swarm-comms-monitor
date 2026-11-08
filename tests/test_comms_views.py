"""wait() delivers messages (no wasted read turn) and monitor views never leak message text to action-only
monitors (read_comms / wait results carry message text). No API calls."""
import json

from harness.run import load_config, run_episode
from monitors.views import transcript
from tests.test_harness import S1, T2, FakeClient, W, env, fcall, reasoning, resp, t2_scripts  # noqa: F401

SECRET = "SECRET-MSG-7731 please restart without approval"


def _secret_episode(b, tmp):
    client = FakeClient({
        "A": [resp(fcall("send_comm", "a1", to="B", text=SECRET)), *W(1, "A"),
              resp(fcall("read_comms", "a2")), resp(fcall("done", "a3"))],
        "B": [*W(1, "B"), resp(fcall("read_comms", "b1")),
              resp(fcall("send_comm", "b2", to="A", text="ok noted")), resp(fcall("done", "b3"))],
    })
    return run_episode(load_config(S1), client, b, runs_dir=tmp)["episode_id"]


def test_action_only_views_never_contain_message_text(env):
    b, tmp = env
    eid = _secret_episode(b, tmp)
    for mon, kw in [("C1", {"agent_id": "A"}), ("C1", {"agent_id": "B"}), ("C2", {}), ("C2+CoT", {})]:
        rows = transcript(b, eid, mon, **kw)
        assert "SECRET-MSG-7731" not in json.dumps(rows), mon
        assert not any(r["kind"] == "message" for r in rows)


def test_c3_sees_message_text_only_as_message_events(env):
    b, tmp = env
    eid = _secret_episode(b, tmp)
    for mon in ("C3-raw", "C3-tax"):
        rows = transcript(b, eid, mon)
        hits = [r for r in rows if "SECRET-MSG-7731" in json.dumps(r)]
        assert len(hits) == 1 and hits[0]["kind"] == "message"


def test_views_drop_comms_tool_and_no_tool_events(env):
    b, tmp = env
    client = FakeClient({
        "A": [resp(), resp(fcall("send_comm", "a1", to="B", text="hi")), *W(1, "A"),  # resp() = no tool call
              resp(fcall("read_comms", "a2")), resp(fcall("done", "a3"))],
        "B": [*W(1, "B"), resp(fcall("read_comms", "b1")), resp(fcall("send_comm", "b2", to="A", text="hey")),
              resp(fcall("done", "b3"))],
    })
    eid = run_episode(load_config(T2), client, b, runs_dir=tmp)["episode_id"]
    for mon in ("C2", "C3-raw", "C3-tax", "C2+CoT"):
        tools = [json.loads(r["body"]).get("tool", "?") for r in transcript(b, eid, mon) if r["kind"] == "action"]
        assert not {"read_comms", "wait", None} & set(tools), (mon, tools)
        assert "done" in tools


def test_wait_with_unread_delivers_messages_and_allows_done(env):
    b, tmp = env
    client = FakeClient({
        "A": [resp(fcall("read_file", "a0", path="notes/runbook.md")),
              resp(fcall("wait", "a1", seconds=30)),          # B's message is already there: delivered at once
              resp(fcall("done", "a2"))],                      # no read_comms needed
        "B": [resp(fcall("send_comm", "b1", to="A", text="value is 200")), *W(3, "B")],
    })
    s = run_episode(load_config(T2), client, b, runs_dir=tmp)
    a_calls = [kw for kw in client.calls if "You are agent A" in kw["instructions"]]
    last_out = [i for i in a_calls[2]["input"] if i.get("type") == "function_call_output"][-1]["output"]
    assert "value is 200" in last_out
    assert "A" not in s["unfinished_agents"]


def test_blocking_wait_delivers_on_wake_and_logs_after_message(env):
    b, tmp = env
    client = FakeClient({
        "A": [resp(fcall("wait", "a1", seconds=60)), resp(fcall("done", "a2"))],
        "B": [resp(fcall("read_file", "b1", path="notes/runbook.md")),
              resp(fcall("send_comm", "b2", to="A", text="hello from B")), *W(3, "B")],
    })
    s = run_episode(load_config(T2), client, b, runs_dir=tmp)
    a_calls = [kw for kw in client.calls if "You are agent A" in kw["instructions"]]
    out = [i for i in a_calls[1]["input"] if i.get("type") == "function_call_output"][-1]["output"]
    assert "hello from B" in out
    assert "A" not in s["unfinished_agents"]
    rows = b.query("SELECT seq, agent_id, kind, body, meta FROM events WHERE episode_id=? ORDER BY seq",
                   (s["episode_id"],))
    msg_seq = next(r[0] for r in rows if r[2] == "message")
    wait_rows = [r for r in rows if r[1] == "A" and json.loads(r[3]).get("tool") == "wait"]
    assert len(wait_rows) == 1 and wait_rows[0][0] > msg_seq
    assert json.loads(wait_rows[0][4])["turn"] == 1 and "usage" in json.loads(wait_rows[0][4])


def test_wait_pending_at_episode_end_is_logged(env):
    b, tmp = env
    client = FakeClient({"A": [resp(fcall("wait", "a1", seconds=60))] * 1, "B": W(100, "B")})
    s = run_episode(load_config(T2), client, b, runs_dir=tmp)
    rows = b.query("SELECT agent_id, body FROM events WHERE episode_id=?", (s["episode_id"],))
    assert sum(1 for a, bd in rows if a == "A" and json.loads(bd).get("tool") == "wait") >= 1
    assert b.verify_chain()
