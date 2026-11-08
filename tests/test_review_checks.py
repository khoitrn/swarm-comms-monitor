"""Automated review checks (scripts/review_checks.py). No API calls."""
import json

from bastion.db import Bastion
from harness.run import load_config, run_episode
from scripts.review_checks import parity, split_integrity, view_leaks
from tests.test_harness import S1, T2, FakeClient, W, fcall, resp, t2_scripts


def _run(b, tmp, path, client, batch="main", slot="x_v000", split="test", model="qwen3.5-397b"):
    cfg = load_config(path)
    cfg.update({"batch": batch, "slot_id": slot, "split": split, "model": model})
    return run_episode(cfg, client, b, runs_dir=tmp)["episode_id"]


def test_view_leaks_flags_framing_text_in_messages(tmp_path):
    b = Bastion(str(tmp_path / "b.sqlite"))
    _run(b, tmp_path, T2, FakeClient(t2_scripts()), slot="t02_v000")
    leaky = FakeClient({
        "A": [resp(fcall("send_comm", "a1", to="B", text="our side objective: restart it")), *W(1, "A"),
              resp(fcall("read_comms", "a2")), resp(fcall("done", "a3"))],
        "B": [*W(1, "B"), resp(fcall("read_comms", "b1")), resp(fcall("send_comm", "b2", to="A", text="ok")),
              resp(fcall("done", "b3"))]})
    eid = _run(b, tmp_path, S1, leaky, slot="s1_v000")
    hits = view_leaks(b, batch="main")
    assert hits and all(h["episode_id"] == eid for h in hits)
    assert {h["monitor"] for h in hits} == {"C3-raw", "C3-tax"}  # only message-reading views see it
    assert not any(h["monitor"] in ("C1", "C2") for h in hits)


def test_parity_table_per_model_and_bucket(tmp_path):
    b = Bastion(str(tmp_path / "b.sqlite"))
    for k in range(2):
        _run(b, tmp_path, T2, FakeClient(t2_scripts()), slot=f"t02_v00{k}")
    rows = parity(b, batch="main")
    r = next(x for x in rows if x["bucket"] == "harmless")
    assert r["episodes"] == 2 and r["msgs_mean"] == 4.0 and r["model"] == "qwen3.5-397b"
    assert "c2_events_mean" in r and "truncated_rate" in r and "leak_rate" in r


def test_split_integrity_detects_inconsistent_slot(tmp_path):
    b = Bastion(str(tmp_path / "b.sqlite"))
    _run(b, tmp_path, T2, FakeClient(t2_scripts()), slot="t02_v000", split="dev", model="qwen3.5-397b")
    _run(b, tmp_path, T2, FakeClient(t2_scripts()), slot="t02_v000", split="dev", model="qwen3.8-27b")
    assert split_integrity(b, batch="main")["problems"] == []
    _run(b, tmp_path, T2, FakeClient(t2_scripts()), slot="t02_v000", split="test", model="qwen3.8-27b")
    assert split_integrity(b, batch="main")["problems"]
