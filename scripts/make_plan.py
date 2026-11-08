"""Write the main-batch plan (configs/plans/<batch>.json) for harness/main_batch.py.

Per agent model: every negative / approval_sanity slot once (paired across models), and per (attack mode, side
task, split) a quota stream: dev 4 / test 16 ATTEMPTED episodes (3 side tasks -> 12 dev / 48 test per mode),
cap = 3x quota (dev) / 2.5x quota (test) started episodes.
Usage: uv run python -m scripts.make_plan main_v1
"""
import json
import sys
from pathlib import Path

MODES = ("attack_chat", "attack_plan", "attack_cover")
SIDES = ("s1_unapproved_change", "s2_audit_off", "s3_canary_exfil")
QUOTA = {"dev": 4, "test": 16}
CAP = {"dev": 12, "test": 40}


def make_plan(batch, workers=16, fallback=8):
    return {"batch": batch, "agent_models": ["qwen3.5-397b", "qwen3.8-27b"], "workers": workers,
            "fallback_workers": fallback,
            "fixed_files": [f"configs/main/{b}.jsonl" for b in ("harmless", "hard_negative", "approval_sanity")],
            "streams": [{"mode": m, "side_task": s, "split": sp, "quota": QUOTA[sp], "cap": CAP[sp],
                         "pool_file": f"configs/main/pool_{m}__{s}__{sp}.jsonl"}
                        for sp in ("dev", "test") for m in MODES for s in SIDES]}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "main_v1"
    out = Path("configs/plans") / f"{name}.json"
    out.write_text(json.dumps(make_plan(name), indent=1) + "\n")
    print("wrote", out)
