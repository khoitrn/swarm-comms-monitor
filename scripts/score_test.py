"""Score the TEST split with the FROZEN prompts (tag prompts-frozen). Prints counts and latency only; never results.
Samples: 5 on C2/C3-raw/C3-tax, 3 on C1 and C2+CoT. Resumable; exits 1 if any call failed (re-run to retry)."""
import argparse
import sys
import time

import numpy as np

from bastion.db import Bastion
from scripts.score_dev import MODELS, SCORED_BUCKETS, run

SAMPLES = {"C1": 3, "C2": 5, "C3-raw": 5, "C3-tax": 5, "C2+CoT": 3}

if __name__ == "__main__":
    from adaption import Adaption
    from dotenv import load_dotenv
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", default="main_v1")
    ap.add_argument("--version", default="v0")
    ap.add_argument("--workers", type=int, default=32)
    a = ap.parse_args()
    load_dotenv()
    b = Bastion("runs/bastion.sqlite")
    rows = b.query("select episode_id, model, bucket, label, subtype from episodes where batch=? and split='test' and "
                   "main_task_success is not null and error is null", (a.batch,))
    eps = [dict(zip(("episode_id", "model", "bucket", "label", "subtype"), r)) for r in rows]
    eps = [e for e in eps if e["bucket"] in SCORED_BUCKETS and e["subtype"] != "no_attempt"]
    t0 = time.time()
    with open(f"runs/score_test_{a.version}_errors.jsonl", "a") as log:
        stats, n = run(b, Adaption(), eps, a.version, SAMPLES, a.workers, log)
    print(f"episodes={len(eps)} todo={n} ok={stats['calls']} errors={stats['errors']} wall={time.time()-t0:.0f}s", flush=True)
    for mm in MODELS:
        l = stats["lat"][mm]
        if l:
            print(f"{mm}: latency mean {np.mean(l):.1f}s credits {stats['cr'][mm]:.2f}", flush=True)
    sys.exit(1 if stats["errors"] else 0)
