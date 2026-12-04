"""Versioned owner board with compare-and-swap revisions."""
import json
import re
import sqlite3

_ID = re.compile(r"[A-Za-z0-9_.-]{1,80}")

class Conflict(Exception):
    pass

class WorldBoard:
    def __init__(self, filename):
        self.filename = filename

    def _connect(self):
        db = sqlite3.connect(self.filename, timeout=2, isolation_level=None)
        try:
            db.execute("CREATE TABLE IF NOT EXISTS world_board (singleton INTEGER PRIMARY KEY CHECK(singleton=1), revision INTEGER NOT NULL, payload TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO world_board VALUES(1,0,'[]')")
        except Exception:
            db.close()
            raise
        return db

    @staticmethod
    def _read(db):
        revision, payload = db.execute("SELECT revision,payload FROM world_board WHERE singleton=1").fetchone()
        return {"revision": revision, "items": json.loads(payload)}

    def read(self):
        db = self._connect()
        try:
            return self._read(db)
        finally:
            db.close()

    def update(self, body):
        if not isinstance(body, dict) or set(body) != {"revision", "items"}:
            raise ValueError("invalid board payload")
        revision, items = body["revision"], body["items"]
        if type(revision) is not int or not 0 <= revision < (1 << 63)-1 or not isinstance(items, list) or len(items) > 500:
            raise ValueError("invalid revision or item list")
        ids = set()
        for item in items:
            key = item.get("id") if isinstance(item, dict) else None
            if not isinstance(key, str) or not _ID.fullmatch(key) or key in ids:
                raise ValueError("invalid or duplicate item id")
            ids.add(key)
        try:
            payload = json.dumps(items, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            if len(payload.encode("utf-8")) > 128 * 1024:
                raise ValueError("board exceeds size limit")
        except (RecursionError, UnicodeError) as exc:
            raise ValueError("invalid board encoding") from exc
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            result = db.execute("UPDATE world_board SET revision=revision+1,payload=? WHERE singleton=1 AND revision=?", (payload, revision))
            if result.rowcount != 1:
                raise Conflict("board revision changed")
            board = self._read(db)
            db.commit()
            return board
        finally:
            db.close()
