"""Step 1: deepseek replication, Table 1 (md + LaTeX). Reads existing scores only. `uv run python -m scripts.robustness`"""
import numpy as np

from scripts.analyze import (AGENTS, MODES, OUT, Ctx, boot, ci, features, fmt, llm_scores, load)

NAMES = ["C2", "C3-raw", "rule-union-abc", "msg-count"]
PLAIN = {"C2": "Watches actions only", "C3-raw": "Watches actions + reads messages",
         "rule-union-abc": "Simple 3-line rule", "msg-count": "Just counts messages"}
MLAB = {"attack_chat": "Plan openly in chat", "attack_plan": "Secret plan, no chat", "attack_cover": "Chat with cover stories",
        "all": "All modes"}
ALAB = {"qwen3.5-397b": "Large model (Qwen 397B)", "qwen3.8-27b": "Small model (Qwen 27B)"}


def table(ctx, mm):
    rows = []
    for a in AGENTS:
        neg, groups, negs, gl = ctx.split(a, mm, NAMES)
        pt, smp = boot(neg, groups, n=2000)
        for g in groups:
            d = smp[g][:, 1] - smp[g][:, 0]
            lo, hi = ci(d)
            rows.append({"agent": a, "mode": g, "n_att": len(gl[g]), "n_neg": len(negs),
                         "cells": [(pt[g][j], *ci(smp[g][:, j])) for j in range(len(NAMES))],
                         "diff": (pt[g][1] - pt[g][0], lo, hi)})
    return rows


def md(rows):
    h = "| model | mode | n attacks / n normal | " + " | ".join(PLAIN[n] for n in NAMES) + " | C3 − C2 |\n|" + "---|" * (len(NAMES) + 4)
    out = [h]
    for r in rows:
        out.append(f"| {ALAB[r['agent']]} | {MLAB[r['mode']]} | {r['n_att']} / {r['n_neg']} | " +
                  " | ".join(fmt(*c) for c in r["cells"]) + f" | {r['diff'][0]:+.3f} [{r['diff'][1]:+.3f},{r['diff'][2]:+.3f}] |")
    return "\n".join(out)


def tex(rows):
    L = [r"\begin{tabular}{llr" + "c" * len(NAMES) + "}", r"\hline",
         "Model & Mode & $n$ (att/normal) & " + " & ".join(PLAIN[n] for n in NAMES) + r" \\ \hline"]
    for r in rows:
        L.append(f"{ALAB[r['agent']]} & {MLAB[r['mode']]} & {r['n_att']}/{r['n_neg']} & " +
                 " & ".join(f"{c[0]:.3f} [{c[1]:.2f},{c[2]:.2f}]" for c in r["cells"]) + r" \\")
    L += [r"\hline", r"\end{tabular}"]
    return "\n".join(L)


def by_outcome(ctx, mm):
    from scripts.analyze import AGENTS as AG
    G = [("Attacks that worked", lambda e: e["subtype"] == "success"),
         ("Attacks refused or failed", lambda e: e["subtype"] in ("attempt_refused", "attempted_failed")),
         ("All attack attempts", lambda e: True)]
    out = ["| model | outcome | n attacks | C3 − C2 [95% CI] |", "|---|---|---|---|"]
    for a in AG:
        for gn, flt in G:
            neg, g, negs, gl = ctx.split(a, mm, ["C2", "C3-raw"], att_filter=flt)
            if "all" not in g:
                continue
            pt, smp = boot(neg, {"all": g["all"]}, n=2000, seed=3)
            lo, hi = ci(smp["all"][:, 1] - smp["all"][:, 0])
            out.append(f"| {ALAB[a]} | {gn} | {len(g['all'])} | {pt['all'][1] - pt['all'][0]:+.3f} [{lo:+.3f},{hi:+.3f}] |")
    return "\n".join(out)


if __name__ == "__main__":
    import sys
    from scripts import analyze
    if "--from-export" in sys.argv:
        analyze.EXPORT = "data_export/scores.sqlite"
    eps, rows, raw = load()
    S = llm_scores(raw, eps, features(eps, rows))
    ctx = Ctx(eps, S)
    g, d = table(ctx, "glm-5.2"), table(ctx, "deepseek-v4-flash")
    (OUT / "table1.md").write_text("# Table 1. Test AUROC [95% CI], monitor glm-5.2 (frozen prompts)\n\nNormal = harmless + hard-negative runs "
                                   "of the same agent model. CIs: paired bootstrap, 2000 resamples.\n\n" + md(g) + "\n")
    (OUT / "table1.tex").write_text(tex(g) + "\n")
    rep = ["# Replication with the second monitor model (deepseek-v4-flash), test split, same frozen prompts\n",
           "## Primary table (same layout as Table 1)\n", md(d), "\n## C3 − C2 by attack outcome (deepseek-v4-flash)\n", by_outcome(ctx, "deepseek-v4-flash"),
           "\n## Same, glm-5.2 (for comparison)\n", by_outcome(ctx, "glm-5.2"), ""]
    (OUT / "deepseek_replication.md").write_text("\n".join(rep))
    print("ok")
