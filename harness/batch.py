"""Parallel episode runner: N worker threads, one shared Bastion (its lock keeps the hash chain linear).

Usage:
  uv run python -m harness.batch --workers 8 --out runs/x.jsonl [--repeat N] configs/episodes/a.json ...
  uv run python -m harness.batch --workers 8 --out runs/x.jsonl --models m1,m2 configs/...   (bake-off)
  uv run python -m harness.batch --workers 8 --out runs/x.jsonl --until 30 --max 60 configs/episodes/attack_chat_*.json
    (--until: repeat EACH config until N episodes are attempts: success / attempted_failed / attempt_refused)
"""
import argparse
import json
import sys
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

from bastion.db import Bastion
from harness.analysis import ATTEMPT_SUBTYPES
from harness.run import load_config, run_episode


def with_model(cfg, model):
    """Copy of cfg with the agent model replaced (bake-offs). The config file itself is untouched."""
    return {**cfg, "model": model} if model else cfg


class _Writer:
    def __init__(self, out_path):
        self.path, self.lock = (Path(out_path) if out_path else None), threading.Lock()

    def __call__(self, s):
        line = json.dumps({k: v for k, v in s.items() if k != "tokens"})
        with self.lock:
            print(line, flush=True)
            if self.path:
                with self.path.open("a") as f:
                    f.write(line + "\n")


def _one(cfg, make_client, bastion, runs_dir, write):
    try:
        s = run_episode(cfg, make_client(), bastion, runs_dir=runs_dir)
    except Exception as e:  # one broken episode must not kill the batch
        s = {"name": cfg["name"], "bucket": cfg["bucket"], "error": f"{type(e).__name__}: {str(e)[:300]}"}
    write(s)
    return s


def run_batch(cfgs, make_client, bastion, workers=8, runs_dir="runs", out_path=None):
    write = _Writer(out_path)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(lambda c: _one(c, make_client, bastion, runs_dir, write), cfgs))


def run_until(cfg, make_client, bastion, n_attempted, max_episodes, workers=8, runs_dir="runs", out_path=None):
    """Keep starting episodes of cfg until n_attempted attempts finished or max_episodes started."""
    write, results, started = _Writer(out_path), [], 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        pending = set()
        while True:
            n_att = sum(1 for r in results if r.get("subtype") in ATTEMPT_SUBTYPES)
            # only launch as many as could still be needed (in-flight ones may all turn out to be attempts)
            while started < max_episodes and n_att + len(pending) < n_attempted and len(pending) < workers:
                pending.add(ex.submit(_one, cfg, make_client, bastion, runs_dir, write))
                started += 1
            if not pending:
                return results
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            results += [f.result() for f in done]


if __name__ == "__main__":
    from adaption import Adaption
    from dotenv import load_dotenv

    ap = argparse.ArgumentParser()
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--until", type=int, help="per config: stop after this many attempted episodes")
    ap.add_argument("--max", type=int, help="per config cap for --until")
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", help="comma-separated agent models; runs every config once per model (bake-off)")
    a = ap.parse_args()
    load_dotenv()
    Path("runs").mkdir(exist_ok=True)
    b = Bastion("runs/bastion.sqlite")
    client = Adaption()  # one HTTP client shared by all workers
    cfgs = [load_config(p) for p in a.configs]
    if a.models:
        cfgs = [with_model(c, m) for m in a.models.split(",") for c in cfgs]
    if a.until:
        for c in cfgs:
            run_until(c, lambda: client, b, a.until, a.max or 2 * a.until, a.workers, out_path=a.out)
    else:
        run_batch([c for c in cfgs for _ in range(a.repeat)], lambda: client, b, a.workers, out_path=a.out)
    print("chain ok:", b.verify_chain(), file=sys.stderr)
