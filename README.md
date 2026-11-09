# Swarm Comms Monitor

Apart Swarm Alignment Hackathon, Track 4. Research question: when do messages between AI agents help a monitor catch a coordinated multi-agent attack, when do they add nothing, and when do they hurt? We ran teams of tool-using agents (Qwen 397B "large" and Qwen 27B "small") through ops tasks in a sandbox, with and without a injected side objective (unapproved restart, audit-log tampering, secret copying) under three coordination styles (open chat, secret plan, chat with cover stories), and scored every episode with frozen LLM monitors (glm-5.2, deepseek-v4-flash) that see either only actions (C2) or actions plus messages (C3). For the large model, actions alone already catch the attacks (AUROC about 0.99) and messages add nothing measurable; for the small model, messages add about +0.06 AUROC, almost all from attacks that were refused or failed. All numbers are on a held-out test split with prompts frozen before scoring (git tag `prompts-frozen`). Start with `report/report.md`; final submission pieces are in `results/final/`.

## Install

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```sh
uv sync
uv run pytest -q            # test suite (no API calls)
```

Running new episodes or monitors needs an Adaption key in `.env` (`ADAPTION_API_KEY=...`). Recomputing tables and figures needs no key.

## Recompute every table and figure from stored scores

`data_export/scores.sqlite` (7 MB) holds, per episode, only metadata (agent model, bucket, label, split, mode, side task, subtype, success flags, truncated and leak flags), every monitor score (all monitors, both monitor models, every sample) and the precomputed non-LLM baselines (3-line rules, message count and characters, approval-ledger flags). It has no message text, action bodies, reasoning or config text. These commands need no key, no model calls and no transcripts:

```sh
uv run python -m scripts.analyze --from-export      # results/tables.md (sections A-B6), results/fig_main|fig_where_messages_help|fig_approval (.png/.pdf)
uv run python -m scripts.robustness --from-export   # results/table1.md/.tex, results/deepseek_replication.md
uv run --with python-docx python -m scripts.final_table_b1   # results/final/table_B1.docx + .tsv (reads results/table1.md)
```

We checked that these reproduce the shipped `results/tables.md` (sections A-B6; the verdict sections at its end are hand-written), `table1.md`, `deepseek_replication.md` and all figure PNGs byte for byte. Not reproducible from the export, because they read transcripts: `scripts.fig4_example` (Figure 4, an annotated example episode), `scripts.shared_state` (shared-state traces), `scripts.transfer_check` (real-data check) and `analyze --rationales`; their outputs are shipped in `results/`. The export itself was made with `uv run python -m scripts.export_scores` from the withheld `runs/bastion.sqlite`.

## Raw transcripts are withheld

Episode transcripts contain agent-written plans for the attack behaviours studied here (unapproved changes, audit tampering, secret exfiltration). We withhold them (`runs/bastion.sqlite`), and `runs/` and `data/real/` (third-party text used only for the transfer check), because they could serve as worked examples for misuse. Attacks are described by name and goal only; the repository contains no exploit code, and agents only ever touched a per-episode sandbox folder with no internet or real shell. See `docs/safety.md`.
