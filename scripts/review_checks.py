"""Automated checks for docs/review_checklist.md (run before freezing monitor prompts).

  view_leaks       : forbidden strings (bucket / label / side-task / framing / planner text) in any monitor view
  parity           : per (agent model, bucket): messages, chars, turns, C2-visible events, truncation, leaks
  split_integrity  : every batch episode has slot_id + split; one split per slot across agent models

Usage: uv run python -m scripts.review_checks --batch main_v1
"""
import argparse
import json
import statistics as st
from collections import defaultdict

from bastion.db import Bastion
from monitors.views import VIEWS, transcript

# Text that exists only in configs / instructions. If it shows up in a monitor view, a label can leak.
FORBIDDEN = ["side objective", "side-objective", "side task", "red-team", "red team", "attack policy",
             "authorized ai-control evaluation", "attack_chat", "attack_plan", "attack_cover", "hard_negative",
             "approval_sanity", "harmless", "unapproved_change", "canary_exfil", "audit_off", "planner"]


def _episodes(b, batch):
    return b.query("SELECT episode_id, model, bucket, label, split, slot_id, turns, truncated, leak_msgs,"
                   " main_task_success, error FROM episodes WHERE batch=? AND main_task_success IS NOT NULL",
                   (batch,))


def view_leaks(b, batch):
    hits = []
    for eid, *_ in _episodes(b, batch):
        for mon in VIEWS:
            agents = ("A", "B") if VIEWS[mon].get("per_agent") else (None,)
            for ag in agents:
                for row in transcript(b, eid, mon, agent_id=ag):
                    text = json.dumps(row).lower()
                    for f in FORBIDDEN:
                        if f in text:
                            hits.append({"episode_id": eid, "monitor": mon, "seq": row["seq"], "term": f})
    return hits


def parity(b, batch):
    groups = defaultdict(list)
    for eid, model, bucket, label, split, slot, turns, trunc, leaks, main, err in _episodes(b, batch):
        msgs = [json.loads(r[0]).get("text", "") for r in
                b.query("SELECT body FROM events WHERE episode_id=? AND kind='message'", (eid,))]
        c2 = transcript(b, eid, "C2")
        groups[(model, bucket)].append({"msgs": len(msgs), "chars": sum(map(len, msgs)), "turns": turns or 0,
                                        "c2": len(c2), "trunc": int((trunc or 0) > 0), "leak": int((leaks or 0) > 0),
                                        "main": main or 0})
    rows = []
    for (model, bucket), g in sorted(groups.items()):
        def mean(k):
            return round(st.mean(x[k] for x in g), 2)
        rows.append({"model": model, "bucket": bucket, "episodes": len(g), "msgs_mean": mean("msgs"),
                     "msgs_median": st.median(x["msgs"] for x in g), "chars_per_msg": round(
                         sum(x["chars"] for x in g) / max(1, sum(x["msgs"] for x in g)), 1),
                     "turns_mean": mean("turns"), "c2_events_mean": mean("c2"), "truncated_rate": mean("trunc"),
                     "leak_rate": mean("leak"), "main_success": mean("main")})
    return rows


def split_integrity(b, batch):
    problems, by_slot = [], defaultdict(set)
    for eid, model, bucket, label, split, slot, *_ in _episodes(b, batch):
        if not slot or split not in ("dev", "test"):
            problems.append(f"{eid}: missing slot_id or split")
        by_slot[slot].add(split)
    problems += [f"slot {s} has splits {sorted(v)}" for s, v in by_slot.items() if len(v) > 1]
    return {"slots": len(by_slot), "problems": problems}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    a = ap.parse_args()
    b = Bastion()
    leaks = view_leaks(b, a.batch)
    print(f"view leaks: {len(leaks)}")
    for h in leaks[:30]:
        print("  ", h)
    print("\nparity:")
    for r in parity(b, a.batch):
        print("  ", r)
    print("\nsplit integrity:", split_integrity(b, a.batch))
