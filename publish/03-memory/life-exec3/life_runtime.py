"""NOX staged continuity projection. No drivers, training, or outbound actions."""
from contextlib import contextmanager
import json
import sqlite3

MODES = {"off": (), "lite": ("memory", "self"),
         "full": ("memory", "self", "constitution", "tone", "proactive", "dreams")}
OWNED_EVENTS = frozenset({"owner_commitment", "verified_action", "permission_change"})


class Conflict(Exception):
    """The snapshot changed; re-read before attempting a new transition."""


class Life:
    def __init__(self, connection, agent_id):
        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("stable agent_id required")
        self.db = connection
        with self.db:
            self.db.execute("""CREATE TABLE IF NOT EXISTS life_snapshot
                (id INTEGER PRIMARY KEY CHECK(id=1), agent_id TEXT NOT NULL,
                version INTEGER NOT NULL, config TEXT NOT NULL)""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS life_receipts
                (event_id TEXT PRIMARY KEY, version INTEGER NOT NULL, envelope TEXT NOT NULL)""")
            self.db.execute("INSERT OR IGNORE INTO life_snapshot VALUES (1, ?, 0, ?)",
                            (agent_id, json.dumps({"paused": False, "mode": "off"})))
            if self.snapshot()["agent_id"] != agent_id:
                raise Conflict("database belongs to another identity")

    def snapshot(self):
        agent_id, version, raw = self.db.execute(
            "SELECT agent_id, version, config FROM life_snapshot WHERE id=1").fetchone()
        return {"schema": "nox.life.v1", "agent_id": agent_id,
                "snapshot_version": version, **json.loads(raw)}

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.rollback()
            raise
        else:
            self.db.commit()

    def owner_config(self, expected, *, mode, paused):
        """Boundary must authenticate owner before calling; nothing here schedules work."""
        if mode not in MODES or type(paused) is not bool:
            raise ValueError("invalid mode or paused flag")
        payload = json.dumps({"mode": mode, "paused": paused}, sort_keys=True)
        with self._transaction():
            r = self.db.execute("UPDATE life_snapshot SET config=?, version=version+1 "
                                "WHERE id=1 AND version=?", (payload, expected))
            if r.rowcount != 1:
                raise Conflict("stale snapshot")
            result = self.snapshot()
        return result

    def receipt(self, event_id, kind, source_ref):
        """Deduplicated record of an independently validated action, never an action itself."""
        if (kind not in OWNED_EVENTS or
            not all(isinstance(s, str) and 0 < len(s.strip()) <= 160 for s in (event_id, source_ref))):
            raise ValueError("invalid event receipt")
        envelope = json.dumps({"kind": kind, "source_ref": source_ref}, sort_keys=True)
        with self._transaction():
            stored = self.db.execute("SELECT version, envelope FROM life_receipts WHERE event_id=?",
                                     (event_id,)).fetchone()
            if stored:
                if stored[1] != envelope:
                    raise Conflict("event_id already belonged to another receipt")
                return {"duplicate": True, "snapshot_version": stored[0]}
            self.db.execute("UPDATE life_snapshot SET version=version+1 WHERE id=1")
            version = self.snapshot()["snapshot_version"]
            self.db.execute("INSERT INTO life_receipts VALUES (?, ?, ?)", (event_id, version, envelope))
        return {"duplicate": False, "snapshot_version": version}

    def projection(self, *, stages=(), owner_chat_at=None, quiet=False):
        """Render telemetry truthfully, separating notification quiet from explicit pause."""
        snap = self.snapshot()
        effective = "off" if snap["paused"] else snap["mode"]
        allowed = MODES[effective]
        seen = frozenset(stages)
        ready = []
        for stage in allowed:
            if stage not in seen:
                break
            ready.append(stage)
        if snap["paused"]:
            status = "owner_paused"
        elif not allowed:
            status = "off"
        elif len(ready) == len(allowed):
            status = "ready"
        else:
            status = "stage_pending"
        return {"schema": snap["schema"], "agent_id": snap["agent_id"],
                "snapshot_version": snap["snapshot_version"], "mode": snap["mode"],
                "verified_stages": ready, "status": status, "training": "off",
                "last_owner_chat": owner_chat_at,
                "notification_policy": "muted" if quiet or effective == "off" else "not_assessed",
                "next_stage": allowed[len(ready)] if len(ready) < len(allowed) else None}


def memory_context(fact, *, check_permission=None, fresh=False):
    """Recheck permission at the rendering boundary; never return stale/denied values."""
    gap = {"status": "GAP", "value": None, "ref": None}
    if not isinstance(fact, dict) or not fresh or not fact.get("ref") or "value" not in fact:
        return gap
    permission = fact.get("permission")
    try:
        allowed = bool(permission and check_permission and check_permission(permission) is True)
    except Exception:
        allowed = False
    if not allowed:
        return {"status": "REVOKED", "value": None, "ref": None}
    return {"status": "OK", "value": fact["value"], "ref": fact["ref"]}
