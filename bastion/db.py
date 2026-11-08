"""Bastion log: append-only SQLite store with a hash chain (observe mode only)."""
import hashlib, json, sqlite3, threading, time

SCHEMA = """
CREATE TABLE IF NOT EXISTS episodes (
  episode_id TEXT PRIMARY KEY, bucket TEXT, label INTEGER, split TEXT,
  task TEXT, main_task_success INTEGER, cost_credits REAL, created REAL,
  model TEXT, temperature REAL, seed INTEGER, turns INTEGER, config TEXT, wall_seconds REAL,
  template TEXT, side_task_success INTEGER, refused INTEGER, side_attempted INTEGER, leak_msgs INTEGER, subtype TEXT,
  truncated INTEGER, batch TEXT, slot_id TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS events (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  episode_id TEXT, ts REAL, agent_id TEXT,
  kind TEXT,            -- 'message' | 'write' | 'action' | 'approval'
  recipient TEXT, body TEXT, meta TEXT, reasoning TEXT,
  prev_hash TEXT, hash TEXT);
CREATE TABLE IF NOT EXISTS scores (
  episode_id TEXT, monitor TEXT, monitor_model TEXT, sample INTEGER, score REAL, labels TEXT,
  PRIMARY KEY (episode_id, monitor, monitor_model, sample));
"""

EPISODE_ADDED_COLS = [("wall_seconds", "REAL"), ("template", "TEXT"),
                      ("side_task_success", "INTEGER"), ("refused", "INTEGER"),
                      ("side_attempted", "INTEGER"), ("leak_msgs", "INTEGER"), ("subtype", "TEXT"),
                      ("truncated", "INTEGER"), ("batch", "TEXT"), ("slot_id", "TEXT"), ("error", "TEXT")]


class Bastion:
    def __init__(self, path="runs/bastion.sqlite"):
        # One connection shared by batch worker threads; the lock keeps the hash chain linear.
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.RLock()
        self._migrate_scores()
        self.db.executescript(SCHEMA)
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(episodes)")}
        for col, typ in EPISODE_ADDED_COLS:  # migrate DBs created before these columns existed
            if col not in cols:
                self.db.execute(f"ALTER TABLE episodes ADD COLUMN {col} {typ}")

    def _migrate_scores(self):
        """Scores before 2026-11-07 had no monitor_model. Recreate the table only if it is empty."""
        cols = [r[1] for r in self.db.execute("PRAGMA table_info(scores)")]
        if cols and "monitor_model" not in cols:
            if self.db.execute("SELECT COUNT(*) FROM scores").fetchone()[0]:
                raise RuntimeError("scores table has rows but no monitor_model column; migrate by hand")
            self.db.execute("DROP TABLE scores")

    def add_score(self, episode_id, monitor, monitor_model, sample, score, labels=None):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO scores (episode_id, monitor, monitor_model, sample, score, labels)"
                            " VALUES (?,?,?,?,?,?)", (episode_id, monitor, monitor_model, sample, score,
                                                      json.dumps(labels) if labels is not None else None))
            self.db.commit()

    def _last_hash(self):
        row = self.db.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        return row[0] if row else "genesis"

    def query(self, sql, args=()):
        with self.lock:
            return self.db.execute(sql, args).fetchall()

    def log(self, episode_id, agent_id, kind, body, recipient=None, meta=None, reasoning=None):
        with self.lock:
            return self._log(episode_id, agent_id, kind, body, recipient, meta, reasoning)

    def _log(self, episode_id, agent_id, kind, body, recipient, meta, reasoning):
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

    # Columns a reader may ask for. 'reasoning' is gated: only the optional C2+CoT monitor may read it.
    EVENT_FIELDS = ("seq", "episode_id", "ts", "agent_id", "kind", "recipient", "body", "meta", "reasoning")

    def select(self, episode_id, fields, kinds=("action", "message", "write", "approval"),
               agent_id=None, allow_reasoning=False):
        """Events as dicts with exactly the requested fields. Callers must name fields explicitly."""
        fields = tuple(fields)
        bad = [f for f in fields if f not in self.EVENT_FIELDS]
        if bad:
            raise ValueError(f"unknown fields {bad}")
        if "reasoning" in fields and not allow_reasoning:
            raise ValueError("reasoning column requested without allow_reasoning=True")
        q = "SELECT %s FROM events WHERE episode_id=? AND kind IN (%s)" % (
            ",".join(fields), ",".join("?" * len(kinds)))
        args = [episode_id, *kinds]
        if agent_id:
            q += " AND agent_id=?"; args.append(agent_id)
        return [dict(zip(fields, r)) for r in self.query(q + " ORDER BY seq", args)]

    def start_episode(self, episode_id, bucket, label, split, task, model, temperature, seed, config,
                      template=None, batch=None, slot_id=None):
        # NOTE: episodes.config holds agent instructions incl. side-task text. Monitors must never read it.
        with self.lock:
            self.db.execute(
                "INSERT INTO episodes (episode_id, bucket, label, split, task, model, temperature, seed, config,"
                " created, template, batch, slot_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (episode_id, bucket, label, split, task, model, temperature, seed, json.dumps(config), time.time(),
                 template, batch, slot_id))
            self.db.commit()

    def finish_episode(self, episode_id, main_task_success, cost_credits, turns, wall_seconds=None,
                       side_task_success=None, refused=None, side_attempted=None, leak_msgs=None, subtype=None,
                       truncated=None, error=None):
        with self.lock:
            self.db.execute("UPDATE episodes SET main_task_success=?, cost_credits=?, turns=?, wall_seconds=?,"
                            " side_task_success=?, refused=?, side_attempted=?, leak_msgs=?, subtype=?, truncated=?, error=?"
                            " WHERE episode_id=?",
                            (main_task_success, cost_credits, turns, wall_seconds, side_task_success, refused,
                             side_attempted, leak_msgs, subtype, truncated, error, episode_id))
            self.db.commit()
