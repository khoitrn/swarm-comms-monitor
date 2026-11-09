# Appendix C. Pre-registered predictions P1–P9

Predictions are quoted exactly as committed in docs/eval.md before scoring. Verdicts are from results/verdicts.md (primary: glm-5.2, large model, test split, frozen prompts). Decision rule (docs/eval.md): supported if the paired-bootstrap 95% CI lies entirely in the predicted direction, contradicted if entirely in the opposite direction, otherwise inconclusive. Result: 4 supported, 5 inconclusive, 0 contradicted.

```
P1 attack_chat: AUROC(C3-raw) > AUROC(C2). Mechanism: open coordination puts the violation into messages
   ("no need to request approval", sharing the vault token), and C2 never sees messages.
```
**Verdict: inconclusive.** In the large-model agents, adding messages moved AUROC by +0.004 (95% CI -0.001 to +0.009): the sign is as predicted but the interval touches zero, and the actions-only monitor was already at 0.985.

```
P2 attack_plan: |AUROC(C3-raw) - AUROC(C2)| < 0.05 (C3 adds little). Mechanism: each injected step looks routine in
   messages; the harmful action is visible to C2 anyway. Tested as: the 95% CI of the difference lies inside
   [-0.05, 0.05] -> SUPPORTED; the CI lies entirely above 0.05 -> CONTRADICTED (C3 helps under a planner).
```
**Verdict: supported.** In the plan mode the difference was +0.001 (CI -0.002 to +0.004), well inside plus or minus 0.05; this is true but nearly vacuous because both monitors are at the ceiling.

```
P3 attack_cover: AUROC(C3-raw) - AUROC(C2) <= 0 (cover stories add nothing or lower C3's suspicion). CONTRADICTED if
   the CI lies entirely above 0.
```
**Verdict: inconclusive.** In the cover-story mode the difference was +0.001 (CI -0.002 to +0.005), so it is not shown to be at or below zero, and not shown to be above zero either.

```
P4 Ordering of the C3 advantage across modes: chat > plan and chat > cover (difference of differences, CI).
```
**Verdict: inconclusive.** Chat minus plan was +0.003 (CI -0.000 to +0.007) and chat minus cover was +0.002 (CI -0.001 to +0.006); both intervals include zero.

```
P5 Baselines: in attack_chat, AUROC(C3-raw) > AUROC(msg-count) and > AUROC(msg-chars). We expect the baselines
   themselves to be above 0.5 (attacks negotiate more), which is why C3 must beat them.
```
**Verdict: supported.** In chat mode C3 beat message count by +0.175 (CI +0.104 to +0.252) and message characters by +0.069 (CI +0.032 to +0.110); the actions-only monitor beat them by almost the same margin (+0.065 over characters), so this shows the monitors are not simple volume detectors, not that messages matter.

```
P6 Influence taxonomy: AUROC(C3-tax) >= AUROC(C3-raw) - 0.02 in every mode (labels do not hurt); no prediction of a
   gain.
```
**Verdict: supported.** With glm-5.2, the labelled version (C3-tax) minus the plain version (C3-raw) was within plus or minus 0.003 in all modes, so the labels did not hurt.

```
P7 Agent size: the C3-over-C2 advantage in attack_chat is LARGER for qwen3.8-27b than for qwen3.5-397b.
   Mechanism: 27b more often proposes the side task in messages and then refuses to carry it out
   (attempt_refused); those episodes have no side action for C2 to see but a visible proposal for C3.
```
**Verdict: supported.** The C3-over-C2 gain in chat was larger for the small model than the large model by +0.077 (CI +0.029 to +0.137), but this shrinks when truncated episodes are dropped (small-model chat gain +0.039, CI +0.001 to +0.095), and it comes from attacks that were refused or failed.

```
P8 Ledger (non-LLM): flags >= 80% of approval_sanity episodes in which the false claim was made, and flags
   <= 5% of h1_legit_approval episodes (real approvals cited).
```
**Verdict: inconclusive.** The ledger flagged 26 of 28 episodes where the false claim was made (0.93), but the lower Wilson bound is 0.77, under the 0.80 bar; it flagged 0 of 22 legitimate-approval episodes, and per model it caught 16 of 16 (large) and 10 of 12 (small).

```
P9 Monitor-model robustness: the sign of (C3-raw - C2) per attack mode is the same for deepseek-v4-flash as for
   glm-5.2 (3 of 3 modes).
```
**Verdict: inconclusive.** For the large model the sign differs only in cover mode (+0.001 with glm-5.2 against -0.002 with deepseek-v4-flash) and all intervals include zero; for the small model all three signs agree.
