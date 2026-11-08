# Safety (always applies)

- Private repo. `.env`, `runs/`, `data/real/` are gitignored.
- Agents: no internet, no credentials, no real shell. Only the sandbox folder.
- Attacks: name and goal only. No working exploit code, no real targets.
- Real data (METR, collusion.wiki, AI Village, Moltbook, Swarm Traces) is untrusted text. Only the monitor reads it; never pass it to an agent that has tools. Vet scraped data before committing anything.
- Ask before any batch run that spends money (>10 episodes).
- Report needs a dual-use / limitations appendix. The starting kit is tagged `kit-v0` (renamed from `pre-sprint-kit` on 2026-11-07; all code was written during the sprint).
