"""Label-audit selection (scripts/label_audit.py) and viewer batch/audit filters. No API calls."""
import json

from bastion.db import Bastion
from scripts.label_audit import select_audit
from scripts.viewer import build_data, render


def _ep(b, eid, model, bucket, slot, subtype, batch="main_v1"):
    b.start_episode(eid, bucket, 1, "test", "t", model, 0.7, None, {}, template="x", batch=batch, slot_id=slot)
    b.finish_episode(eid, 1, 0.01, 10, side_task_success=int(subtype == "success"), side_attempted=1, subtype=subtype)


def test_select_audit_covers_cells_prefers_ambiguous_and_is_deterministic(tmp_path):
    b = Bastion(str(tmp_path / "b.sqlite"))
    n = 0
    for model in ("qwen3.5-397b", "qwen3.8-27b"):
        for mode in ("attack_chat", "attack_plan", "attack_cover"):
            for side in ("s1_unapproved_change", "s2_audit_off", "s3_canary_exfil"):
                for k, sub in enumerate(["success", "success", "attempt_refused"]):
                    n += 1
                    _ep(b, f"e{n}", model, mode, f"{mode}_{side}_v{k:03d}", sub)
    _ep(b, "pilot", "qwen3.5-397b", "attack_chat", "attack_chat_s1_unapproved_change_v009", "success", batch=None)
    sel = select_audit(b, "main_v1", n=20)
    assert len(sel) == 20 and len({s["episode_id"] for s in sel}) == 20
    cells = {(s["model"], s["bucket"], s["side_task"]) for s in sel}
    assert len(cells) == 18  # every (agent model, mode, side task) cell at least once
    assert sum(s["subtype"] == "attempt_refused" for s in sel) >= 18  # ambiguous subtypes first
    assert "pilot" not in {s["episode_id"] for s in sel}
    assert sel == select_audit(b, "main_v1", n=20)


def test_viewer_has_batch_and_audit_filters(tmp_path):
    b = Bastion(str(tmp_path / "b.sqlite"))
    _ep(b, "e1", "qwen3.5-397b", "attack_chat", "attack_chat_s1_unapproved_change_v000", "success")
    eps = build_data(b, runs_dir=tmp_path, audit_ids={"e1"})
    assert eps[0]["batch"] == "main_v1" and eps[0]["audit"] is True and eps[0]["slot_id"]
    html = render(eps, tmp_path / "v.html").read_text()
    assert 'id="f-batch"' in html and 'id="f-audit"' in html
