# Handoff (volatile state: update at the end of every task, newest first)

## 2026-11-07 11:56 CT (Checkpoint 1)
**State:** API check passes on both models with the new key. Native function calling works, including the round trip (function_call -> function_call_output). Reasoning comes back as a `reasoning` output item with the text in `content[].text` (type `reasoning_text`). `summary` is empty and there's no encrypted_content. Usage gives in/out/reasoning tokens but no cost field.
**Cost (est. credits from docs prices):** glm-53-flash ~0.00004/call (167 in/34 out); qwen3.5-397b ~0.0006/call (280 in/119 out). Credit-to-USD rate unknown.
**Next:** Phase 3 harness (waiting on user OK).

## 2026-11-07 11:54 CT (Phase 2, blocked)
**State:** Phase 1 done: git init, .gitignore (.env not tracked), uv project (py3.11, adaption 0.19.0), stats.py + Bastion "chain ok: True"; tagged `pre-sprint-kit`. check_keys.py written (function call + round-trip, reasoning, usage -> credits from docs price table).
**Blocked:** every call returns 401 "Invalid or revoked API key". `.env` line 1 `ADAPTION_API_KEY` is only 19 chars; line 2 is a bare key with no `NAME=`. That bare key was accidentally printed in the session transcript, so rotate it.
**Next:** user puts a fresh key in `.env` as `ADAPTION_API_KEY=pt_live_...` (single line), then re-run `uv run python check_keys.py` -> Checkpoint 1.
**Docs notes:** no reasoning request param documented; usage has no cost field (credits/1M: glm-53-flash 0.15/0.50, qwen3.5-397b 0.55/3.50); `store` defaults false.

## 2026-11-07 11:40 CT
**State:** Kit files exist: bastion/db.py (tested), eval/stats.py (tested), docs/. No harness yet. No episodes run.
**Next:**
1. check_keys.py: one tiny Adaption call each to glm-53-flash and qwen3.5-397b. Does function calling work? Is reasoning returned?
2. Build harness/ per docs/design.md. Run 1 harmless episode, print SQLite rows + verify_chain().
3. Cost tracker; run 3 harmless episodes, report avg cost and turns.
**Gate:** if no episode is logging by 1:00 PM CT, cut to the simplest 2-agent task. Add nothing new.
**Deadlines:** submit v1 Sun 6:00 PM CT; hard deadline Mon 6:59 AM CT.

## Parking lot (ideas NOT to build now)
- Bastion enforce mode, stealth arm, honeypots / agent mailbox, Swarm Traces SIEM replay, chess-cheater evasion-cost metric, technique-spread (H3).
