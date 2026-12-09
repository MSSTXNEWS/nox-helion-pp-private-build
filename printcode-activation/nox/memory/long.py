"""ACT-MEM LONG: долговременная доказательная память (S03-стиль). Готовность: TL2 (K1: схема сверить с S03).

SQLite append-only: факт принимается только с источником и SHA; правка = новая версия (supersedes), не перезапись.
Секреты не пишутся (secrets_guard). Консолидация (сон) — из WORKING через consolidate().
"""
from __future__ import annotations
import sqlite3, time
from pathlib import Path
from ..common import state_dir, sha256_text, Hold
from ..safety import secrets_guard

SCHEMA = """CREATE TABLE IF NOT EXISTS facts(
 id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, value TEXT NOT NULL, source TEXT NOT NULL,
 source_sha TEXT NOT NULL, ts REAL NOT NULL, supersedes INTEGER, verified INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_key ON facts(key,ts);"""

class LongMemory:
    def __init__(self, path=None):
        self.path = Path(path) if path else state_dir() / "memory_long.sqlite"
        self.db = sqlite3.connect(self.path, timeout=20)
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.executescript(SCHEMA)
    def put(self, key: str, value: str, source: str, source_sha: str = "", verified: bool = False) -> int:
        secrets_guard.assert_clean(value, "memory.long")
        if not source:
            raise Hold("LONG_NEEDS_SOURCE")
        prev = self.db.execute("SELECT id FROM facts WHERE key=? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
        cur = self.db.execute("INSERT INTO facts(key,value,source,source_sha,ts,supersedes,verified) VALUES(?,?,?,?,?,?,?)",
                              (key, value, source, source_sha or sha256_text(value), time.time(), prev[0] if prev else None, int(verified)))
        self.db.commit(); return cur.lastrowid
    def get(self, key: str):
        r = self.db.execute("SELECT value,source,verified FROM facts WHERE key=? ORDER BY id DESC LIMIT 1", (key,)).fetchone()
        return {"value": r[0], "source": r[1], "verified": bool(r[2])} if r else None
    def history(self, key: str) -> list:
        return self.db.execute("SELECT id,value,ts,supersedes FROM facts WHERE key=? ORDER BY id", (key,)).fetchall()
