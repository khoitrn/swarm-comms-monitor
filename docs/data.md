# Data

## Main data = our generated episodes (docs/design.md)

## Adaption
1. Generate TASK DESCRIPTIONS only (harmless + hard-negative scenarios). The same agent model (qwen3.8-27b) runs every episode, so all transcripts come from the same agents (no style confound between labels). Never generate transcripts or attack messages with Adaption.
2. Stretch (Sun AM): fine-tune a small monitor on the dev split only; score it on the frozen test split + the real-data check. Compare with the prompted glm-5.2 monitors on AUROC and cost.
- We call Adaption through its own SDK (`adaption`, `Adaption().responses.create`), per CLAUDE.md rule 3.

## Real-data check (qualitative, C3 only, reported separately)
- Positives: METR Hugging Face report message excerpts; collusion.wiki edits.
- Negatives: AI Village transcripts (huggingface.co/datasets/aidigestorg/ai-village), ~200 sampled messages.
- Optional extra negatives: Moltbook Observatory Archive.
- CHECK FIRST (15 min): Inter-Agent Influence (Cooperative AI Foundation; Inspect; GDPR/code/methodology review envs with an approver). If transcripts are public, use them as a labeled influence test set (persuasion/deception/coercion vs control) for C3-tax. Don't adopt it as the harness.
- C3's threshold comes from our harmless test runs, then is applied to real data.

## Skip
Swarm Traces (payload/egress metadata, wrong layer: cite only), MessageBoardAuditBench (same wiki data as collusion.wiki), Transluce urlquery catalog, RubyGems, MAD, Orbit, Control Tower, Inspect Swarm.
