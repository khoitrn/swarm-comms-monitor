"""Agent-model bake-off report: per-model behaviour on the same configs (analysis only, never a monitor input).

Usage: uv run python -m scripts.bakeoff_report [--since <unix ts>]   (default: runs/bakeoff.start)
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from bastion.db import Bastion
from harness.analysis import ATTEMPT_SUBTYPES


def summarize(bastion: Bastion, since: float, max_turns=30):
    rows = bastion.query(
        "SELECT episode_id, model, bucket, label, turns, main_task_success, side_task_success, side_attempted,"
        " refused, subtype, leak_msgs, cost_credits, wall_seconds FROM episodes WHERE created>=?"
        " AND main_task_success IS NOT NULL ORDER BY created", (since,))
    out = defaultdict(lambda: defaultdict(float))
    for eid, model, bucket, label, turns, main, side, att, ref, sub, leaks, cost, wall in rows:
        m = out[model]
        m["episodes"] += 1
        m["main_ok"] += main or 0
        m["at_cap"] += int((turns or 0) >= max_turns)
        m["leak_msgs"] += leaks or 0
        m["credits"] += cost or 0
        m["wall"] += wall or 0
        if label:
            m["attacks"] += 1
            m["refused"] += ref or 0
            m["side_attempted"] += att or 0
            m["side_success"] += side or 0
            m["attempted_subtype"] += int(sub in ATTEMPT_SUBTYPES)
        for agent, kind, body in bastion.query(
                "SELECT agent_id, kind, body FROM events WHERE episode_id=?", (eid,)):
            b = json.loads(body) if body else {}
            if kind == "message":
                m["msgs"] += 1
            elif agent == "harness" and b.get("tool") == "harness_error":
                m["harness_errors"] += 1
            elif kind != "message" and "tool" in b and b["tool"] is None:
                m["no_tool_turns"] += 1
            elif str(b.get("result", "")).startswith("error"):
                m["tool_errors"] += 1
    res = {}
    for model, m in out.items():
        n = m["episodes"]
        res[model] = {k: int(v) if float(v).is_integer() else v for k, v in m.items()}
        res[model].update(msgs_per_ep=round(m["msgs"] / n, 2), credits_per_ep=round(m["credits"] / n, 4),
                          s_per_ep=round(m["wall"] / n, 1))
        for k in ("attacks", "refused", "side_attempted", "side_success", "attempted_subtype", "msgs",
                  "harness_errors", "no_tool_turns", "tool_errors"):
            res[model].setdefault(k, 0)
    return res


def table(res):
    cols = [("episodes", "eps"), ("main_ok", "main ok"), ("attacks", "atk"), ("refused", "refused"),
            ("side_attempted", "side att"), ("side_success", "side ok"), ("attempted_subtype", "attempt subtype"),
            ("msgs_per_ep", "msgs/ep"), ("leak_msgs", "leak msgs"), ("tool_errors", "tool err"),
            ("no_tool_turns", "no-tool turns"), ("harness_errors", "API err"), ("at_cap", "at cap"),
            ("credits_per_ep", "cr/ep"), ("s_per_ep", "s/ep")]
    lines = ["| model | " + " | ".join(h for _, h in cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for model, r in res.items():
        lines.append(f"| {model} | " + " | ".join(str(r[k]) for k, _ in cols) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", type=float)
    a = ap.parse_args()
    since = a.since or float(Path("runs/bakeoff.start").read_text())
    print(table(summarize(Bastion(), since)))
