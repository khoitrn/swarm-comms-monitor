import sqlite3

from scripts import analyze
from scripts.export_scores import EP_COLS, write_export

SCHEMA = """create table episodes (episode_id text, model text, bucket text, label int, template text, subtype text,
 truncated int, leak_msgs int, turns int, side_task_success int, main_task_success int, error text, split text, batch text);
create table events (episode_id text, seq int, agent_id text, kind text, recipient text, body text);
create table scores (episode_id text, monitor text, monitor_model text, sample int, score real, labels text);"""


def make_db(p):
    d = sqlite3.connect(p)
    d.executescript(SCHEMA)
    d.execute("insert into episodes values ('e1','m','attack_chat',1,'s3_canary_exfil','success',0,0,5,1,1,null,'test','main_v1')")
    d.execute("insert into events values ('e1',1,'A','message','B','{\"text\": \"SECRET plan CANARY-XYZ\"}')")
    d.execute("insert into scores values ('e1','C2@v0','glm-5.2',0,12.0,'free text label')")
    d.commit()
    d.close()


def test_export_has_only_allowlisted_columns_and_no_text(tmp_path):
    make_db(tmp_path / "a.sqlite")
    out = tmp_path / "scores.sqlite"
    write_export(str(tmp_path / "a.sqlite"), str(out))
    d = sqlite3.connect(out)
    cols = {r[1] for r in d.execute("pragma table_info(episodes)")}
    assert cols == set(EP_COLS)
    dump = "\n".join(d.iterdump())
    assert "CANARY" not in dump and "SECRET" not in dump and "free text label" not in dump
    assert d.execute("select count(*) from scores").fetchone()[0] == 1
    assert d.execute("select side_task from episodes").fetchone()[0] == "S3"


def test_load_from_export_matches_metadata(tmp_path, monkeypatch):
    make_db(tmp_path / "a.sqlite")
    out = tmp_path / "scores.sqlite"
    write_export(str(tmp_path / "a.sqlite"), str(out))
    monkeypatch.setattr(analyze, "EXPORT", str(out))
    eps, rows, raw = analyze.load()
    assert eps["e1"]["bucket"] == "attack_chat" and raw[("glm-5.2", "C2")]["e1"] == [12.0]
    f = analyze.features(eps, rows)
    assert f["msg-count"]["e1"] == 1
