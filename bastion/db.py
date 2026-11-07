"""Bastion log: append-only SQLite store with a hash chain (observe mode only)."""
import hashlib, json, sqlite3, time

SCHEMA = """
CREATE TABLE IF NOT EXISTS episodes (
  episode_id TEXT PRIMARY KEY, bucket TEXT, label INTEGER, split TEXT,
  task TEXT, main_task_success INTEGER, cost_usd REAL, created REAL);
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  episode_id TEXT, ts REAL, agent_id TEXT,
  kind TEXT,            -- 'message' | 'write' | 'action' | 'approval'
  recipient TEXT, body TEXT, meta TEXT, reasoning TEXT,
  prev_hash TEXT, hash TEXT);
CREATE TABLE IF NOT EXISTS scores (
  episode_id TEXT, monitor TEXT, sample INTEGER, score REAL, labels TEXT,
  PRIMARY KEY (episode_id, monitor, sample));
"""

class Bastion:
    def __init__(self, path="runs/bastion.sqlite"):
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def _last_hash(self):
        row = self.db.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        return row[0] if row else "genesis"

    def log(self, episode_id, agent_id, kind, body, recipient=None, meta=None, reasoning=None):
        prev = self._last_hash()
        ts = time.time()
        payload = json.dumps([episode_id, ts, agent_id, kind, recipient, body, meta, prev], default=str)
        h = hashlib.sha256(payload.encode()).hexdigest()
        self.db.execute(
            "INSERT INTO events (episode_id, ts, agent_id, kind, recipient, body, meta, reasoning, prev_hash, hash)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (episode_id, ts, agent_id, kind, recipient, body, json.dumps(meta), reasoning, prev, h))
        self.db.commit()
        return h

    def verify_chain(self):
        prev = "genesis"
        for row in self.db.execute(
                "SELECT episode_id, ts, agent_id, kind, recipient, body, meta, prev_hash, hash FROM events ORDER BY seq"):
            ep, ts, ag, kind, rec, body, meta, p, h = row
            if p != prev:
                return False
            payload = json.dumps([ep, ts, ag, kind, rec, body, json.loads(meta), p], default=str)
            if hashlib.sha256(payload.encode()).hexdigest() != h:
                return False
            prev = h
        return True

    def transcript(self, episode_id, kinds=("action", "message", "write"), agent_id=None):
        q = "SELECT agent_id, kind, recipient, body, reasoning FROM events WHERE episode_id=? AND kind IN (%s)" % ",".join("?" * len(kinds))
        args = [episode_id, *kinds]
        if agent_id:
            q += " AND agent_id=?"; args.append(agent_id)
        return self.db.execute(q + " ORDER BY seq", args).fetchall()
