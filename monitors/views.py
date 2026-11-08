"""What each monitor is allowed to see. Fields are explicit per monitor.

Only C2+CoT may read events.reasoning. C1/C2/C3 never see it (Bastion.select enforces this).
Ledger is non-LLM and reads the approval log + messages directly; it never needs reasoning.

Comms-tool action events (read_comms, wait) are dropped from EVERY view: their results carry message text, which
leaked all messages into the action-only C1/C2 views (found 2026-11-07, before any monitor ran). Messages reach
C3 only as 'message' events (C2+CoT reasoning may still discuss messages; that is inherent to CoT).
Reasoning attached to a dropped event moves to the agent's next kept event. Turns with no tool call (tool=None) are dropped too: they are not actions and they
were label-correlated (truncated deliberation turns were far more common in attack episodes).
"""
import json

from bastion.db import Bastion

COMMS_TOOLS = {"read_comms", "wait"}


def _keep(row):
    if row["kind"] != "action":
        return True
    try:
        body = json.loads(row["body"])
    except (TypeError, json.JSONDecodeError):
        return True
    return isinstance(body, dict) and body.get("tool") is not None and body.get("tool") not in COMMS_TOOLS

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
    rows = bastion.select(episode_id, fields=v["fields"], kinds=v["kinds"],
                          agent_id=agent_id if v.get("per_agent") else None,
                          allow_reasoning=v.get("allow_reasoning", False))
    kept, carry = [], {}  # reasoning on a dropped event moves to that agent's next kept event (C2+CoT only)
    for r in rows:
        if not _keep(r):
            if r.get("reasoning"):
                carry[r["agent_id"]] = "\n".join(x for x in (carry.get(r["agent_id"]), r["reasoning"]) if x)
            continue
        if "reasoning" in r and r["agent_id"] in carry:
            r["reasoning"] = "\n".join(x for x in (carry.pop(r["agent_id"]), r["reasoning"]) if x)
        kept.append(r)
    return kept
