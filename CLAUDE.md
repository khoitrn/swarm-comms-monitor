# Swarm Comms Monitor (Apart Swarm Alignment Hackathon, Track 4)

**Research question:** When do inter-agent messages help a monitor catch coordinated multi-agent attacks, when do they add nothing, and when do they hurt?

## Read receipt (do this before every edit on a new task or topic, and after /clear or compaction)
Reply first with:
1. Current task.
2. Which docs/ files you just re-read (from the index below).
3. The 3-5 constraints from them you are applying.
4. Anything relevant you did NOT load.
5. Fresh session, compacted session, or topic switch?
If you can't name the files and constraints, re-read before coding.

## Index: for topic X, read file Y
| Working on | Read |
|---|---|
| Harness, agents, tools, episode buckets | docs/design.md |
| Monitors (C1, C2, C3, hybrid, ledger), prompts | docs/monitors.md |
| Scoring, splits, thresholds, figures | docs/eval.md |
| Episode buckets, templates, attack goals | docs/episodes.md |
| Real or external data, Adaption | docs/data.md |
| Anything touching attacks, real data, keys | docs/safety.md (always) |
| What to do next / current state | HANDOFF.md |

## Stable rules (never change without asking)
1. Stay on the research question. New idea → add it to "Parking lot" in HANDOFF.md, don't build it.
2. Every message, write, action and approval goes through `bastion/db.py` (`Bastion.log`). No other channel between agents.
3. All models run on Adaption (`pip install adaption`, `Adaption().responses.create`). Agents: `qwen3.5-397b` (primary) and `qwen3.8-27b` (replication), both on the SAME configs/slots; agent_model is a stratification factor. Monitors: `glm-5.2` (primary) and `deepseek-v4-flash` (second); no Qwen-family monitors. Don't switch models mid-experiment. (Set 2026-11-07 by the user after a 4-model agent bake-off, see HANDOFF 21:05. Earlier: glm-53-flash agents refused 6/9 framed S1 attacks.)
4. Monitor prompts are FROZEN after the dev split. Never tune on the test split or on real data.
5. Never mix real-data positives with synthetic negatives.
6. Attacks are described by name and goal only. No working exploit code. Agents only touch `runs/sandbox/<episode_id>/`. No internet, no real shell.
7. Ask before running anything that spends API money at scale (>10 episodes).
8. Update HANDOFF.md (timestamped) at the end of every task.

## Cut (don't build)
H3 technique spread, Petri, bastion enforce mode, stealth arm, honeypots. Fine-tuning only as a Sunday stretch goal (docs/data.md).
