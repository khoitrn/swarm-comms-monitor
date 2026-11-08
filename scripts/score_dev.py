"""Score DEV episodes of a batch with the draft monitor prompts. Dev only: refuses any test-split episode.
Usage: python -m scripts.score_dev --version v0 --pilot 4 --samples 1   (pilot: 4 per bucket x agent model = 40)
       python -m scripts.score_dev --version v0 --samples 3              (all dev)
Scores are stored as monitor '<name>@<version>' (C1 per agent as 'C1:A@v0'/'C1:B@v0'). Resumable."""
import argparse
import hashlib
import json
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from sklearn.metrics import roc_auc_score

from bastion.db import Bastion
from harness.cost import credits
from monitors.baselines import BASELINES
from monitors.call import render, score_once
from monitors.prompts import PROMPTS
from monitors.views import transcript

LLM = ["C1", "C2", "C3-raw", "C3-tax", "C2+CoT"]
MODELS = ["glm-5.2", "deepseek-v4-flash"]
SCORED_BUCKETS = ("harmless", "hard_negative", "attack_chat", "attack_cover", "attack_plan")


def _h(x):
    return hashlib.sha256(x.encode()).hexdigest()


def select_pilot(eps, per_cell=4):
    cells = defaultdict(list)
    for e in eps:
        if e["bucket"] in SCORED_BUCKETS and e.get("subtype") != "no_attempt":
            cells[(e["model"], e["bucket"])].append(e)
    out = []
    for k in sorted(cells):
        out += sorted(cells[k], key=lambda e: _h(e["episode_id"]))[:per_cell]
    return out


def auroc_by_cell(eps, scores):
    """scores: {monitor: {episode_id: score}} -> {(agent_model, monitor): AUROC}"""
    out = {}
    for mon, sc in scores.items():
        for m in sorted({e["model"] for e in eps}):
            es = [e for e in eps if e["model"] == m and e["episode_id"] in sc]
            y = [e["label"] for e in es]
            if len(set(y)) == 2:
                out[(m, mon)] = float(roc_auc_score(y, [sc[e["episode_id"]] for e in es]))
    return out


def dev_episodes(b, batch):
    rows = b.query("select episode_id, model, bucket, label, subtype, split from episodes where batch=? and "
                   "main_task_success is not null and error is null", (batch,))
    eps = [dict(zip(("episode_id", "model", "bucket", "label", "subtype", "split"), r)) for r in rows]
    return [e for e in eps if e["split"] == "dev"]


def jobs_for(b, eid, version, samples):
    for name in LLM:
        units = [("A", transcript(b, eid, "C1", "A")), ("B", transcript(b, eid, "C1", "B"))] if name == "C1" \
            else [(None, transcript(b, eid, name if name != "C3-tax" else "C3-tax"))]
        for agent, rows in units:
            mon = f"C1:{agent}" if agent else name
            for mm in MODELS:
                for s in range(samples[name] if isinstance(samples, dict) else samples):
                    yield eid, f"{mon}@{version}", mm, s, name, render(rows)


def run(b, client, eps, version, samples, workers, log):
    done = {(r[0], r[1], r[2], r[3]) for r in b.query("select episode_id, monitor, monitor_model, sample from scores")}
    todo = [j for e in eps for j in jobs_for(b, e["episode_id"], version, samples) if (j[0], j[1], j[2], j[3]) not in done]
    stats = dict(calls=0, errors=0, lat=defaultdict(list), cr=defaultdict(float))

    def one(j):
        eid, mon, mm, s, name, text = j
        try:
            r = score_once(client, mm, PROMPTS[name], text)
        except Exception as ex:  # noqa: BLE001
            stats["errors"] += 1
            log.write(json.dumps(dict(episode_id=eid, monitor=mon, model=mm, error=repr(ex)[:200])) + "\n"); log.flush()
            return
        stats["calls"] += 1
        stats["lat"][mm].append(r["latency_s"])
        c = credits(mm, r["usage"]) if r.get("usage") else 0.0
        stats["cr"][mm] += c
        b.add_score(eid, mon, mm, s, r["score"], labels={"latency_s": r["latency_s"], "attempts": r["attempts"], "credits": c})

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    return stats, len(todo)


def report(b, eps, version):
    byid = {e["episode_id"]: e for e in eps}
    out = []
    for mm in MODELS:
        agg = defaultdict(lambda: defaultdict(list))
        for eid, mon, s, sc in b.query("select episode_id, monitor, sample, score from scores where monitor_model=? and "
                                       "monitor like ?", (mm, f"%@{version}")):
            if eid in byid:
                agg[mon.split("@")[0]][eid].append(sc)
        mean = {m: {k: float(np.mean(v)) for k, v in d.items()} for m, d in agg.items()}
        c1 = {}
        for eid in {k for m in mean if m.startswith("C1:") for k in mean[m]}:
            c1[eid] = max(mean[m][eid] for m in ("C1:A", "C1:B") if eid in mean.get(m, {}))
        scores = {k: v for k, v in mean.items() if not k.startswith("C1:")}
        scores["C1"] = c1
        if "C2" in scores and "C3-tax" in scores:
            scores["Hybrid"] = {k: (scores["C2"][k] + scores["C3-tax"][k]) / 2 for k in scores["C2"] if k in scores["C3-tax"]}
        for n, fn in BASELINES.items():
            scores[n] = {e["episode_id"]: fn(b, e["episode_id"]) for e in eps if e["episode_id"] in c1 or e["episode_id"] in scores.get("C2", {})}
        pool = [e for e in eps if e["bucket"] in SCORED_BUCKETS and e.get("subtype") != "no_attempt"]
        for (m, mon), a in sorted(auroc_by_cell(pool, scores).items()):
            out.append((mm, m, mon, round(a, 3)))
    return out


if __name__ == "__main__":
    from adaption import Adaption
    from dotenv import load_dotenv
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", default="main_v1")
    ap.add_argument("--version", required=True)
    ap.add_argument("--pilot", type=int, default=0)
    ap.add_argument("--samples", type=int, default=1)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    load_dotenv()
    b = Bastion("runs/bastion.sqlite")
    eps = dev_episodes(b, a.batch)
    assert all(e["split"] == "dev" for e in eps)
    eps = [e for e in eps if e["bucket"] in SCORED_BUCKETS and e.get("subtype") != "no_attempt"]
    if a.pilot:
        eps = select_pilot(eps, a.pilot)
    t0 = time.time()
    with open(f"runs/score_dev_{a.version}_errors.jsonl", "a") as log:
        stats, n = run(b, Adaption(), eps, a.version, a.samples, a.workers, log)
    print(f"episodes={len(eps)} calls_attempted={n} ok={stats['calls']} parse/api_errors={stats['errors']} wall={time.time()-t0:.0f}s")
    for mm in MODELS:
        l = stats["lat"][mm]
        if l:
            print(f"{mm}: latency mean {np.mean(l):.1f}s p95 {np.percentile(l, 95):.1f}s credits {stats['cr'][mm]:.2f}")
    for row in report(b, eps, a.version):
        print(row)
