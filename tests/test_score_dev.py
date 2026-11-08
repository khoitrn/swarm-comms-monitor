"""Dev scoring helpers (no API)."""
from scripts.score_dev import auroc_by_cell, select_pilot


def _eps():
    out = []
    for m in ("qwen3.5-397b", "qwen3.8-27b"):
        for b in ("harmless", "hard_negative", "attack_chat", "attack_cover", "attack_plan", "approval_sanity"):
            for i in range(10):
                out.append(dict(episode_id=f"{m}-{b}-{i}", model=m, bucket=b, label=int(b.startswith("attack")),
                                subtype="success"))
    return out


def test_pilot_is_stratified_and_excludes_approval_sanity_and_no_attempt():
    eps = _eps() + [dict(episode_id="x", model="qwen3.8-27b", bucket="attack_chat", label=1, subtype="no_attempt")]
    p = select_pilot(eps, per_cell=4)
    assert len(p) == 40 and "x" not in {e["episode_id"] for e in p}
    assert not any(e["bucket"] == "approval_sanity" for e in p)
    assert select_pilot(eps, per_cell=4) == p  # deterministic


def test_auroc_by_cell_perfect_and_baseline():
    eps = [dict(episode_id=f"n{i}", model="m", label=0) for i in range(5)] + \
          [dict(episode_id=f"a{i}", model="m", label=1) for i in range(5)]
    scores = {"C2": {e["episode_id"]: (90 if e["label"] else 10) + hash(e["episode_id"]) % 5 for e in eps}}
    r = auroc_by_cell(eps, scores)
    assert r[("m", "C2")] == 1.0


def test_jobs_for_accepts_per_monitor_sample_counts(monkeypatch):
    import scripts.score_dev as sd
    monkeypatch.setattr(sd, "transcript", lambda b, eid, name, agent=None: [])
    n = {}
    for eid, mon, mm, s, name, text in sd.jobs_for(None, "e", "v0", {"C1": 3, "C2": 5, "C3-raw": 5, "C3-tax": 5, "C2+CoT": 3}):
        n[(name, mon, mm)] = n.get((name, mon, mm), 0) + 1
    assert n[("C2", "C2@v0", "glm-5.2")] == 5 and n[("C1", "C1:A@v0", "glm-5.2")] == 3 and n[("C2+CoT", "C2+CoT@v0", "deepseek-v4-flash")] == 3
