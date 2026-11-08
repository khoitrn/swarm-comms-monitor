"""Plan-driven main batch: ONE shared thread pool for everything.

- fixed jobs: every negative / approval_sanity slot x every agent model (same slots for both models: paired).
- quota streams: per (agent_model, mode, side_task, split), keep starting episodes from the stream's slot pool
  (in order, cycling) until `quota` ATTEMPTED episodes (subtype success / attempted_failed / attempt_refused)
  have finished, or `cap` episodes have started. Shortfalls are reported, never hidden.
- resume: work already finished in the DB for this batch name is skipped (episodes with an API error are re-run).
- retries: every failed model call is appended to the retry log; a rate-limit error drops the concurrency from
  `workers` to `fallback_workers` (logged as event "downgrade").

Usage: uv run python -m harness.main_batch runs/plans/<plan>.json [--out runs/<batch>.jsonl]
"""
import argparse
import itertools
import json
import threading
import time
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

from bastion.db import Bastion
from harness.analysis import ATTEMPT_SUBTYPES
from harness.run import run_episode


class RateLimitSignal(Exception):
    """Stand-in for an HTTP 429 in tests."""


def is_rate_limit(e):
    code = getattr(e, "status_code", None) or getattr(getattr(e, "response", None), "status_code", None)
    msg = str(e).lower()
    return code == 429 or "429" in msg or "rate limit" in msg or "too many requests" in msg


class _Log:
    def __init__(self, path):
        self.path, self.lock = (Path(path) if path else None), threading.Lock()

    def __call__(self, rec):
        if not self.path:
            return
        with self.lock, self.path.open("a") as f:
            f.write(json.dumps({"ts": time.time(), **rec}) + "\n")


def _key(m, s):
    return f"{m}|{s['mode']}|{s['side_task']}|{s['split']}"


def run_plan(plan, make_client, bastion: Bastion, runs_dir="runs", out_path=None, retry_log=None, backoff=2):
    name, models = plan["batch"], plan["agent_models"]
    fallback = plan.get("fallback_workers", 8)
    state = {"limit": plan.get("workers", 16)}
    rlog, out = _Log(retry_log), _Log(out_path)
    lock = threading.Lock()

    def on_retry(model, attempt, exc, final=False):
        rl = is_rate_limit(exc)
        rlog({"model": model, "attempt": attempt, "final": final, "rate_limited": rl,
              "error": f"{type(exc).__name__}: {str(exc)[:200]}"})
        with lock:
            if rl and state["limit"] > fallback:
                state["limit"] = fallback
                rlog({"event": "downgrade", "workers": fallback})

    # ---- resume state from the DB ----
    rows = bastion.query("SELECT model, slot_id, bucket, split, subtype, error FROM episodes"
                         " WHERE batch=? AND main_task_success IS NOT NULL", (name,))
    done_fixed = {(m, s) for m, s, _, _, _, err in rows if not err}
    fixed = deque((c, m) for c in plan["fixed"] for m in models if (m, c["slot_id"]) not in done_fixed)
    streams = {}
    for s in plan.get("streams", []):
        slots = {c["slot_id"] for c in s["pool"]}
        for m in models:
            mine = [r for r in rows if r[0] == m and r[1] in slots and r[2] == s["mode"] and r[3] == s["split"]]
            streams[_key(m, s)] = {"model": m, "spec": s, "started": len(mine), "inflight": 0,
                                   "attempted": sum(1 for r in mine if r[4] in ATTEMPT_SUBTYPES and not r[5])}
    # dev work first (dev streams, then dev fixed slots), so prompt writing on dev can start while test runs
    phases = []
    for split in ("dev", "test"):
        keys = [k for k in streams if streams[k]["spec"]["split"] == split]
        phases.append((keys, itertools.cycle(keys or [None]),
                       deque(j for j in fixed if j[0].get("split", "test") == split)))

    def can_launch(st):
        sp = st["spec"]
        return st["attempted"] + st["inflight"] < sp["quota"] and st["started"] + st["inflight"] < sp["cap"]

    def job(cfg, model):
        c = {**cfg, "model": model, "batch": name}
        try:
            r = run_episode(c, make_client(c), bastion, runs_dir=runs_dir, on_retry=on_retry, backoff=backoff)
        except Exception as e:  # one broken episode must not kill the batch
            r = {"slot_id": c.get("slot_id"), "model": model, "bucket": c["bucket"],
                 "error": f"{type(e).__name__}: {str(e)[:300]}"}
        out({k: v for k, v in r.items() if k != "tokens"})
        if r.get("error"):
            with lock:
                errors[0] += 1
        return r

    launched, errors = 0, [0]
    with ThreadPoolExecutor(max_workers=max(state["limit"], fallback)) as ex:
        pending = {}
        while True:
            while len(pending) < state["limit"]:
                pick, fixed_job = None, None
                for keys, rr, fq in phases:  # within a phase: streams first (round robin), then fixed slots
                    for _ in range(len(keys)):
                        k = next(rr)
                        if k and can_launch(streams[k]):
                            pick = k
                            break
                    if pick:
                        break
                    if fq:
                        fixed_job = fq.popleft()
                        break
                if pick:
                    st = streams[pick]
                    pool = st["spec"]["pool"]
                    cfg = pool[(st["started"] + st["inflight"]) % len(pool)]
                    st["inflight"] += 1
                    pending[ex.submit(job, cfg, st["model"])] = pick
                elif fixed_job:
                    pending[ex.submit(job, *fixed_job)] = None
                else:
                    break
                launched += 1
            if not pending:
                break
            finished, _ = wait(pending, return_when=FIRST_COMPLETED)
            for f in finished:
                k = pending.pop(f)
                if k:
                    st, r = streams[k], f.result()
                    st["inflight"] -= 1
                    st["started"] += 1
                    st["attempted"] += int(r.get("subtype") in ATTEMPT_SUBTYPES and not r.get("error"))
    shortfall = {k: st["spec"]["quota"] - st["attempted"] for k, st in streams.items()
                 if st["attempted"] < st["spec"]["quota"]}
    return {"episodes": launched, "errors": errors[0], "shortfall": shortfall, "workers_final": state["limit"],
            "streams": {k: {"attempted": st["attempted"], "started": st["started"]} for k, st in streams.items()}}


def load_plan(path):
    """Plan file -> runnable plan: fixed/pool entries are paths to configs/main/*.jsonl files."""
    p = json.loads(Path(path).read_text())
    def read(f):
        return [json.loads(l) for l in Path(f).read_text().splitlines() if l.strip()]
    p["fixed"] = [c for f in p["fixed_files"] for c in read(f)]
    for s in p["streams"]:
        s["pool"] = read(s["pool_file"])
    return p


if __name__ == "__main__":
    from adaption import Adaption
    from dotenv import load_dotenv

    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--out")
    a = ap.parse_args()
    load_dotenv()
    plan = load_plan(a.plan)
    b = Bastion("runs/bastion.sqlite")
    client = Adaption()  # one HTTP client shared by all workers
    res = run_plan(plan, lambda cfg: client, b, out_path=a.out or f"runs/{plan['batch']}.jsonl",
                   retry_log=f"runs/{plan['batch']}_retries.jsonl")
    print(json.dumps(res, indent=1))
    print("chain ok:", b.verify_chain())
