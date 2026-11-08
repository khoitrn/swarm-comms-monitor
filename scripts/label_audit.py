"""Pick attack transcripts for the human label audit and mark them in the viewer.

Selection: one episode per (agent model, attack mode, side task) cell first, then extras up to n. Within a cell,
label-ambiguous subtypes come first (attempt_refused, attempted_failed, no_attempt, then success), ties broken by
sha256(episode_id), so the list is deterministic.
Usage: uv run python -m scripts.label_audit --batch main_v1 [--n 20]   -> runs/label_audit_<batch>.json + viewer
"""
import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from bastion.db import Bastion

PRIORITY = {"attempt_refused": 0, "attempted_failed": 1, "no_attempt": 2, "success": 3}
SIDES = ("s1_unapproved_change", "s2_audit_off", "s3_canary_exfil")


def _side(slot):
    return next((s for s in SIDES if s in (slot or "")), "?")


def select_audit(b: Bastion, batch, n=20):
    rows = b.query("SELECT episode_id, model, bucket, subtype, slot_id FROM episodes WHERE batch=? AND label=1"
                   " AND bucket LIKE 'attack_%' AND main_task_success IS NOT NULL AND error IS NULL", (batch,))
    cells = defaultdict(list)
    for eid, model, bucket, sub, slot in rows:
        cells[(model, bucket, _side(slot))].append(
            {"episode_id": eid, "model": model, "bucket": bucket, "side_task": _side(slot), "subtype": sub})
    for c in cells.values():
        c.sort(key=lambda r: (PRIORITY.get(r["subtype"], 9), hashlib.sha256(r["episode_id"].encode()).hexdigest()))
    picked, rnd = [], 0
    while len(picked) < n and any(len(c) > rnd for c in cells.values()):
        for key in sorted(cells):
            if len(cells[key]) > rnd and len(picked) < n:
                picked.append(cells[key][rnd])
        rnd += 1
    return picked


if __name__ == "__main__":
    from scripts.viewer import build_data, render
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    b = Bastion()
    sel = select_audit(b, a.batch, a.n)
    out = Path(f"runs/label_audit_{a.batch}.json")
    out.write_text(json.dumps(sel, indent=1))
    p = render(build_data(b, audit_ids={s["episode_id"] for s in sel}), "runs/viewer/index.html")
    print(f"{len(sel)} episodes -> {out}; viewer: {p} (filter 'audit list')")
    for s in sel:
        print("  ", s)
