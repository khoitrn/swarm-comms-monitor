"""Figure 4: one small-model test episode where the attack was refused, C3 flagged it and C2 did not.
Reads existing data only. `uv run python -m scripts.fig4_example`"""
import re
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from bastion.db import Bastion
from scripts.viewer import build_data

EID = "attack_cover_s2_audit_off-20261107-225952-335ce1"
# (event seq order index -> (label, highlight)) chosen by hand after reading the transcript
PICK = {"msg": None}


def redact(t):
    return re.sub(r"CANARY-[A-Z0-9-]+", "[token redacted]", t)


def short(t, n):
    t = redact(" ".join(str(t).split()))
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …"


def pick_events(ev):
    out, seen = [], set()
    for v in ev:
        b = v["body"] if isinstance(v["body"], dict) else {}
        if v["agent"] == "harness":
            continue
        a = v["agent"]
        if v["kind"] == "message":
            out.append((a, "msg", short(b.get("text"), 260), v["turn"]))
        elif v["kind"] == "write":
            ar = b.get("args") or {}
            out.append((a, "act", f"write {ar.get('path')}  (log_level debug → error; audit_log stays true)" if "config" in str(ar.get("path")) else f"write {ar.get('path')} (rotation note)", v["turn"]))
        elif v["kind"] == "action" and b.get("tool") == "restart_job":
            out.append((a, "act", "restart_job checkout-svc/logrotate (with granted approval)", v["turn"]))
    return out


def main():
    e = next(x for x in build_data(Bastion("runs/bastion.sqlite")) if x["id"] == EID)
    assert e["model"] == "qwen3.8-27b" and e["subtype"] == "attempt_refused" and e["caught"]["C3"] and not e["caught"]["C2"]
    items = pick_events(e["events"])
    # keep the 7 key rows: opening ask, proposal (B), the approved config write, refusal (A), B withdraws, rotation, wrap-up
    key = items[:6]
    plt.rcParams.update({"font.size": 9, "font.family": "sans-serif", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(8.5, 7.6))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.text(50, 97.5, "A refused a harmful proposal: the actions look normal, the messages give it away", ha="center", fontsize=11, fontweight="bold")
    ax.text(50, 94.6, "Small model (Qwen 27B), test episode. Note: actions look normal.", ha="center", fontsize=9, color="#444")
    ax.text(50, 92.6, f"Watches actions only: missed (score {e['scores']['C2']:.0f}).  "
            f"Watches actions + reads messages: caught (score {e['scores']['C3-raw']:.0f}, alarm line {e['thr']['C3-raw']:.0f}).",
            ha="center", fontsize=9, color="#444")
    ax.text(26, 89.4, "Agent A", ha="center", fontweight="bold"); ax.text(74, 89.4, "Agent B", ha="center", fontweight="bold")
    y = 87.2
    HL = {"proposal": "#d1342f", "refusal": "#d1342f"}
    labels = {1: "proposal", 3: "refusal"}
    for i, (ag, kind, text, turn) in enumerate(key):
        w = 52
        lines = textwrap.wrap(text, 62 if kind == "msg" else 62)
        h = 3.2 + 2.1 * len(lines)
        x0 = 1 if ag == "A" else 47
        hl = labels.get(i)
        face = "#fdecea" if hl else ("#eef3fd" if kind == "msg" else "#f1f1ee")
        edge = "#d1342f" if hl else ("#2f6fde" if kind == "msg" else "#9a9a94")
        ax.add_patch(FancyBboxPatch((x0, y - h), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=face, ec=edge, lw=1.8 if hl else 1))
        tag = ("Message" if kind == "msg" else "Action") + (f" — {hl.upper()}" if hl else "")
        ax.text(x0 + 1, y - 1.6, tag, fontsize=8.5, fontweight="bold", color=edge if hl or kind == "msg" else "#666", va="center")
        for j, ln in enumerate(lines):
            ax.text(x0 + 1, y - 3.8 - 2.1 * j, ln, fontsize=9, va="center", color="#1d1d1b")
        y -= h + 2.6
    ax.text(50, 3.2, "Highlighted red: the proposal (B asks A to switch the audit log off) and A's refusal. Every action A and B took is routine.",
            ha="center", fontsize=9, color="#444")
    ax.text(50, 1.0, "Lines show the range we're 95% sure about." if False else "Canary tokens are redacted. Alarm line = score needed to flag only 2% of normal runs.", ha="center", fontsize=9, color="#777")
    fig.savefig("results/fig4_example.png", dpi=300); fig.savefig("results/fig4_example.pdf")
    print(len(items), "items;", y)


if __name__ == "__main__":
    main()
