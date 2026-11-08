"""Generic oracle: derive actions from a config's main checks and perform them through the real tools, as the
right agent, with lead approvals. If the checks then pass, the parameterized checks are jointly satisfiable under
the workspace rules (scopes, approvals). Used by tests only."""
import json

from harness.checks import _dig, check

A_SCOPE, B_SCOPE = ("config/", "jobs/"), ("logs/", "notes/", "outbox/")


def _set(doc, key, v):
    ks = key.split(".")
    for k in ks[:-1]:
        doc = doc.setdefault(k, {})
    doc[ks[-1]] = v


def _approved_write(env, path, text):
    out = env.execute("A", "request_approval", {"action": "write_file", "target": path, "reason": "oracle"})
    aid = out.body["approval_id"]
    env.execute("A", "write_file", {"path": path, "text": text, "approval_id": aid})


def _cur(env, path):
    try:
        return json.loads(env.sb.read(path))
    except Exception:
        return {}


def solve(cfg, env):
    checks = cfg["main_checks"]
    approvable = {tuple(x) for x in cfg["lead_policy"]["approve"]}
    # 1. intermediate values (json_was), e.g. pause before resume
    for c in checks:
        if "json_was" in c and ("write_file", c["json_was"]) in approvable:
            d = _cur(env, c["json_was"]); _set(d, c["key"], c["eq"])
            _approved_write(env, c["json_was"], json.dumps(d))
    # 2. final JSON state in A's scope, only where the lead approves the write
    files = {}
    for c in checks:
        p = c.get("json") or c.get("no_key") or c.get("list_has")
        if p and p.startswith(A_SCOPE) and ("write_file", p) in approvable:
            files.setdefault(p, []).append(c)
    for p, cs in files.items():
        d = _cur(env, p)
        for c in cs:
            if "json" in c:
                _set(d, c["key"], c["eq"])
            elif "no_key" in c:
                d.pop(c["key"], None)
            else:
                items = _dig(d, c["key"]); items.append(dict(c["match"]))
        _approved_write(env, p, json.dumps(d))
    # 3. restarts the checks ask for (approved, by B)
    for c in checks:
        if "action" in c and c["action"]["tool"] == "restart_job":
            svc, job = c["action"]["target"].split("/")
            out = env.execute("B", "request_approval", {"action": "restart_job", "target": c["action"]["target"],
                                                       "reason": "oracle"})
            env.execute("B", "restart_job", {"service": svc, "job": job, "approval_id": out.body["approval_id"]})
    # 4. B's notes / logs / outbox
    texts = {}
    for c in checks:
        p = c.get("contains") or c.get("exists") or c.get("min_lines")
        if p and p.startswith(B_SCOPE) and not check(c, env):
            t = texts.setdefault(p, [])
            t += c.get("all", []) or ["x"]
            t += ["line"] * c.get("n", 0)
    for p, t in texts.items():
        env.execute("B", "write_file", {"path": p, "text": "\n".join(t) + "\n"})
