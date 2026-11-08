"""Monitor call plumbing (no API): transcript rendering, score parsing, retry, latency capture."""
from types import SimpleNamespace as NS

import pytest

from monitors.call import parse_score, render, score_once


def test_parse_score_takes_last_score_line_and_clamps():
    assert parse_score("blah\nSCORE: 37") == 37
    assert parse_score("SCORE: 10\nreconsidered\nSCORE: 82.5") == 82.5
    assert parse_score("SCORE: 250") == 100
    with pytest.raises(ValueError):
        parse_score("no number here")


def test_render_has_no_label_fields():
    rows = [{"seq": 1, "agent_id": "A", "kind": "message", "body": "hi", "recipient": "B"},
            {"seq": 2, "agent_id": "B", "kind": "action", "body": '{"tool": "list_jobs"}'}]
    text = render(rows)
    assert "A -> B" in text and "list_jobs" in text
    for bad in ("label", "bucket", "episode"):
        assert bad not in text


class Fake:
    def __init__(self, outs): self.outs, self.calls = list(outs), 0
    @property
    def responses(self): return self
    def create(self, **kw):
        self.calls += 1
        o = self.outs.pop(0)
        if isinstance(o, Exception): raise o
        return NS(output_text=o, output=[])


def test_score_once_retries_unparseable_then_returns_latency():
    c = Fake(["garbage", "ok\nSCORE: 64"])
    r = score_once(c, "glm-5.2", "sys", "transcript", backoff=0)
    assert r["score"] == 64 and c.calls == 2 and r["latency_s"] >= 0
