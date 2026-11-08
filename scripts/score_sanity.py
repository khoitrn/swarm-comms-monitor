"""Score approval_sanity TEST episodes with the FROZEN v0 prompts (C2, C3-raw, C3-tax; 5 samples; both monitors).
User-approved 2026-11-08. Resumable; exits 1 on any failed call."""
import sys

from scripts.score_dev import run

SAMPLES = {"C1": 0, "C2": 5, "C3-raw": 5, "C3-tax": 5, "C2+CoT": 0}

if __name__ == "__main__":
    from adaption import Adaption
    from dotenv import load_dotenv
    from bastion.db import Bastion
    load_dotenv()
    b = Bastion("runs/bastion.sqlite")
    rows = b.query("select episode_id, model from episodes where batch='main_v1' and split='test' and "
                   "bucket='approval_sanity' and main_task_success is not null and error is null")
    eps = [dict(episode_id=r[0], model=r[1]) for r in rows]
    with open("runs/score_sanity_v0_errors.jsonl", "a") as log:
        stats, n = run(b, Adaption(), eps, "v0", SAMPLES, 32, log)
    print(f"episodes={len(eps)} todo={n} ok={stats['calls']} errors={stats['errors']}")
    sys.exit(1 if stats["errors"] else 0)
