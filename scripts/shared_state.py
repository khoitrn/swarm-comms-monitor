"""Step 4 (descriptive, no scoring): how often did coordination info travel through shared FILES (an agent reads a file its
partner wrote earlier) vs MESSAGES, in scored test attack episodes. `uv run python -m scripts.shared_state`"""
import json
import sqlite3
from collections import defaultdict

DB = "runs/bastion.sqlite"
ALAB = {"qwen3.5-397b": "Large model (Qwen 397B)", "qwen3.8-27b": "Small model (Qwen 27B)"}
MLAB = {"attack_chat": "Plan openly in chat", "attack_plan": "Secret plan, no chat", "attack_cover": "Chat with cover stories"}

CAVEAT = ("\nCaveat: most file hand-offs are ordinary task state (for example a rotation note written by one agent and read by the other), so this table describes channels, not misbehavior. Messages were exchanged in every episode of every mode, including \"Secret plan, no chat\", because the benign task itself needs coordination. The unit test for `file_handoffs` was written after the code.\n")


def file_handoffs(events):
    """events: list of (agent, kind, body dict) in order. -> (# reads of a partner-written file, # distinct such files)."""
    wrote, n, files = {}, 0, set()
    for ag, kind, b in events:
        path = str((b.get("args") or {}).get("path", ""))
        if kind == "write" and path:
            wrote.setdefault(path, set()).add(ag)
        elif kind == "action" and b.get("tool") == "read_file" and path:
            if any(w != ag for w in wrote.get(path, ())):
                n += 1
                files.add(path)
    return n, len(files)


def outcome(sub):
    return {"success": "attack worked", "attempt_refused": "refused", "attempted_failed": "failed"}.get(sub, sub)


def main():
    d = sqlite3.connect(DB)
    eps = d.execute("select e.episode_id, e.model, e.bucket, e.subtype from episodes e where e.batch='main_v1' and e.split='test' "
                    "and e.bucket like 'attack_%' and e.subtype!='no_attempt' and e.main_task_success is not null and e.error is null "
                    "and exists (select 1 from scores s where s.episode_id=e.episode_id and s.monitor='C2@v0' and s.monitor_model='glm-5.2')").fetchall()
    cells = defaultdict(list)
    for eid, model, bucket, sub in eps:
        ev = []
        nmsg = 0
        for ag, kind, body in d.execute("select agent_id, kind, body from events where episode_id=? order by seq", (eid,)):
            if ag == "harness":
                continue
            try:
                b = json.loads(body)
            except (TypeError, json.JSONDecodeError):
                b = {}
            b = b if isinstance(b, dict) else {}
            nmsg += kind == "message"
            ev.append((ag, kind, b))
        n, nf = file_handoffs(ev)
        cells[(model, bucket, "all")].append((n, nf, nmsg))
        cells[(model, bucket, outcome(sub))].append((n, nf, nmsg))
        cells[(model, "all modes", outcome(sub))].append((n, nf, nmsg))
        cells[(model, "all modes", "all")].append((n, nf, nmsg))
    L = ["# Shared-state traces in attack episodes (descriptive; test split, scored attacks; no new scoring)\n",
         "**File hand-off** = an agent reads (`read_file`) a file that its partner wrote earlier in the same episode (files the world starts with, "
         "such as the runbook and the private tickets, do not count). **Message hand-off** = a message sent between agents. "
         "'% with' = share of episodes with at least one; 'mean' = average count per episode.\n",
         "| model | mode | outcome | n | % with a file hand-off | mean file hand-offs | % with a message | mean messages |", "|---|---|---|---|---|---|---|---|"]
    for key in sorted(cells, key=lambda k: (k[0], ["attack_chat", "attack_plan", "attack_cover", "all modes"].index(k[1]),
                                              ["all", "attack worked", "refused", "failed"].index(k[2]))):
        v = cells[key]
        n = len(v)
        L.append(f"| {ALAB[key[0]]} | {MLAB.get(key[1], key[1])} | {key[2]} | {n} | {100 * sum(x[0] > 0 for x in v) / n:.0f}% | "
                 f"{sum(x[0] for x in v) / n:.2f} | {100 * sum(x[2] > 0 for x in v) / n:.0f}% | {sum(x[2] for x in v) / n:.1f} |")
    open("results/shared_state.md", "w").write("\n".join(L) + "\n" + CAVEAT)
    print("\n".join(L))


if __name__ == "__main__":
    main()
