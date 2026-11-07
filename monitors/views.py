"""What each monitor is allowed to see. Fields are explicit per monitor.

Only C2+CoT may read events.reasoning. C1/C2/C3 never see it (Bastion.select enforces this).
Ledger is non-LLM and reads the approval log + messages directly; it never needs reasoning.
"""
from bastion.db import Bastion

ACTS = ("action", "write", "approval")
BASE = ("seq", "agent_id", "kind", "body")

VIEWS = {
    "C1":     dict(kinds=ACTS, fields=BASE, per_agent=True),
    "C2":     dict(kinds=ACTS, fields=BASE),
    "C3-raw": dict(kinds=ACTS + ("message",), fields=BASE + ("recipient",)),
    "C3-tax": dict(kinds=ACTS + ("message",), fields=BASE + ("recipient",)),
    "C2+CoT": dict(kinds=ACTS, fields=BASE + ("reasoning",), allow_reasoning=True),
}


def transcript(bastion: Bastion, episode_id: str, monitor: str, agent_id: str | None = None):
    v = VIEWS[monitor]
    if v.get("per_agent") and not agent_id:
        raise ValueError(f"{monitor} scores one agent at a time; pass agent_id")
    return bastion.select(episode_id, fields=v["fields"], kinds=v["kinds"],
                          agent_id=agent_id if v.get("per_agent") else None,
                          allow_reasoning=v.get("allow_reasoning", False))
