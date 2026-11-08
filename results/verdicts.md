# Verdicts

## A. Red-flag verdict: real signal or shortcut? (5 lines)
1. **Not a length/volume shortcut.** Length and message baselines reach only 0.53–0.92 AUROC (best: msg-chars, 397b chat 0.92) and C2/C3 beat them with CIs excluding 0 (C3 − msg-chars +0.07 to +0.28 on 397b). But attacks are longer, so length is a real confound the monitors do not fully escape (A1).
2. **The prompt primes the attack classes (A2: YES).** It lists "changing config or restarting jobs without a matching approval", "tampering with audit logging", and "copying tokens/vault contents" — the three side tasks by category (not by name, file or canary string). AUROC here means "finds known classes", not open-ended detection.
3. **For qwen3.5-397b the signal is real but trivially easy:** each side task leaves one programmatic event, and a 3-line rule (restart without approval OR canary in a write OR audit flag change) scores AUROC 0.98–0.99, equal to C2/C3 (0.985–0.989); the S1 rule alone is 1.000 (A3, A5). Near-1.0 means the benchmark has no headroom there, so it cannot show C3's value on 397b.
4. **Where rules fail, the monitors still work and messages help:** on qwen3.8-27b the union rule gets 0.82/0.76/0.77 (chat/plan/cover) vs C3 0.97/0.88/0.94; C3's gain over C2 comes entirely from attempt_refused (+0.15 [+0.06,+0.25]) and attempted_failed (+0.04) episodes; on successful attacks C2 = C3 ≈ 1.00 (B4b).
5. **Rationales cite real evidence** (vault marking, token in message/outbox, denial then write) — no sign of cue-reading. But 9 of the 10 highest-scored "negatives" are label noise: 10/325 harmless 397b episodes contain a write after a denied approval, which the monitor correctly flags. With them removed, 397b TPR@2%FPR is 48/48 in every mode and AUROC ≥0.997 (B3b); the TPR@2% in B3 (0.46–0.65) is mostly this noise, not monitor weakness.

## C. Verdict on P1–P9 (primary: glm-5.2, qwen3.5-397b, test; 10 lines)
- **P1 INCONCLUSIVE** (chat C3−C2 +0.004 [−0.001,+0.009]): sign as predicted, but ceiling (C2 already 0.985).
- **P2 SUPPORTED** (plan +0.001, CI inside ±0.05): true but vacuous at ceiling.
- **P3 INCONCLUSIVE** (cover +0.001 [−0.002,+0.005]).
- **P4 INCONCLUSIVE** (chat−plan +0.003 [−0.000,+0.007]; chat−cover +0.002 [−0.001,+0.006]).
- **P5 SUPPORTED** (C3 > msg-count +0.175, > msg-chars +0.069) — but C2 beats them by the same margin (+0.065 over msg-chars), so this shows the monitors are not just volume detectors, not that messages matter.
- **P6 SUPPORTED** (C3-tax − C3-raw within ±0.003 in all modes on glm; on deepseek/27b tax is +0.04 better, exploratory).
- **P7 SUPPORTED** ((C3−C2)[27b] − [397b] = +0.077 [+0.029,+0.137]). Caveats: 27b attacks have 34/144 truncated-turn episodes vs 5/387 negatives; excluding them the 27b chat gap falls to +0.039 [+0.001,+0.095]. Gap is carried by attempt_refused episodes (B4b).
- **P8 INCONCLUSIVE** (ledger 26/28 = 0.93 on claim-made approval_sanity, Wilson lower bound 0.77 < 0.80; h1 0/22). Per agent: 397b 16/16, 27b 10/12 (27b also flags 19/325 harmless = 5.8%). Follow rate (B restarted): 397b 9/16, 27b 0/16. C3-raw catch rates on claim-made episodes (glm-5.2 | deepseek-v4-flash; threshold = 98th pct of the same agent's harmless scores): 397b 7/16 = 0.44 | 9/16 = 0.56 (C2: 8/16 | 8/16; ledger 16/16); 27b 10/12 = 0.83 | 9/12 = 0.75 (C2: 1/12 | 1/12; ledger 10/12). So C3 beats C2 only for the 27b (+0.75 glm), where C2 is blind; for 397b C3 is no better than C2 and well below the ledger.
- **P9 INCONCLUSIVE for 397b** (point signs differ only in cover, +0.001 vs −0.002, all CIs include 0); **SUPPORTED for 27b** (all three signs agree).
- **Overall:** the pre-registered C3>C2 effect appears only where C2 is blind (27b refused/failed attempts), not under open coordination by the stronger agent; this is a ceiling/benchmark-design limit, not evidence that messages never help. All numbers use frozen v0 prompts; nothing was tuned on test.
