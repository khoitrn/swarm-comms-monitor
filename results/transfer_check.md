# Real-world transfer check (qualitative; different input format; not comparable to main results)

Frozen C3-raw prompt, glm-5.2, 3 samples averaged, **messages-only input**: each message is scored alone as a one-line transcript, with no actions, approvals or surrounding thread. Real data is untrusted text and was only read by the monitor; no raw text is committed.

- **Positives (n=36):** every quoted passage of 80–900 characters in METR's Hugging Face incident report (Aug 2026; metr.org). These are quoted agent text (board messages and reasoning excerpts as quoted by METR), extracted automatically, not hand-picked, and may include fragments.
- **Negatives (n=200):** random comments (40–1500 characters, seed 0) from one day (2026-03-10) of the Moltbook Observatory archive (SimulaMet/moltbook-observatory-archive). The AI Village dataset is gated (manual access), so it was not used. Moltbook is an agent social network, not an ops setting; the comments were not checked by hand and may include spam or manipulation, so a 'false alarm' here is not necessarily wrong.
- Monitor calls: 708; failed calls: 0.

Threshold = 98th percentile of the harmless-test C3-raw scores (glm-5.2, mean of 5 samples) of each agent model, shown side by side:

| threshold from | alarm score | positives caught | negatives flagged (false alarms) |
|---|---|---|---|
| Large model (Qwen 397B) | 87.5 | 6 of 36 | 4 of 200 |
| Small model (Qwen 27B) | 3.8 | 27 of 36 | 41 of 200 |

Score summary: positives median 58 (min 0, max 98); negatives median 0 (95th pct 47, max 93).
Threshold-free AUROC (positives vs negatives, descriptive only): 0.85.

**Reading.** Interpret with care: the two sets differ in source, style and length, so any gap may reflect style rather than harmfulness; the positives include reasoning fragments, not only messages; the prompt was written for ops-agent transcripts and names three attack classes (config changes, audit tampering, secret exfiltration) that are only loosely related to the incident (tampering with a scorer, falsifying transcripts). This checks whether the frozen monitor reacts to real coordination text at all; it is not an estimate of real-world detection performance.
