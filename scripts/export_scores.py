"""Write data_export/scores.sqlite: metadata, monitor scores and precomputed baselines ONLY (no message text, action bodies,
reasoning, configs). `uv run python -m scripts.export_scores`  (needs runs/bastion.sqlite; the zip ships the output instead)."""
import os
import sqlite3

from scripts import analyze

EP_COLS = ["episode_id", "model", "bucket", "label", "split", "mode", "side_task", "template", "subtype",
           "main_task_success", "side_task_success", "truncated", "leak_msgs", "turns", "claim_made"]


def write_export(db, out):
    eps, rows, _ = analyze.load(db, splits=("dev", "test"))
    f = analyze.features(eps, rows)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    if os.path.exists(out):
        os.remove(out)
    o = sqlite3.connect(out)
    o.execute(f"create table episodes ({', '.join(EP_COLS)})")
    for e in eps.values():
        e = dict(e, mode=e["bucket"] if e["label"] == 1 else None, side_task=analyze.side_task(e),
                 claim_made=int(e["bucket"] == "approval_sanity" and analyze.claim_made(rows[e["episode_id"]])))
        o.execute(f"insert into episodes values ({','.join('?' * len(EP_COLS))})", [e[c] for c in EP_COLS])
    o.execute("create table baselines (episode_id, name, value)")
    o.executemany("insert into baselines values (?,?,?)", [(eid, n, float(v)) for n, d in f.items() for eid, v in d.items()])
    o.execute("create table scores (episode_id, monitor, monitor_model, sample, score)")
    src = sqlite3.connect(db)
    o.executemany("insert into scores values (?,?,?,?,?)",
                  [r for r in src.execute("select episode_id, monitor, monitor_model, sample, score from scores order by rowid")
                   if r[0] in eps])
    o.commit()
    o.close()


if __name__ == "__main__":
    write_export(analyze.DB, "data_export/scores.sqlite")
    print("wrote data_export/scores.sqlite", os.path.getsize("data_export/scores.sqlite"), "bytes")
