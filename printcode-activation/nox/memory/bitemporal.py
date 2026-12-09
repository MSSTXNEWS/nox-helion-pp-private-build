"""IMP-MEM-001/003 + CAN-RULE-038 + CAN-BLK-011: bi-temporal факты и мягкое забывание. Готовность: TL1 (клон).

Две оси времени: valid_time (когда факт верен в мире) и record_time (когда мы узнали). Таблица ТОЛЬКО добавляется (append-only):
правка = новое утверждение; «забыть» = событие invalidate (причина, кто), НЕ удаление; restore = событие restore.
Поправка/отзыв переживает рестарт (SQLite). Запросы: as_of(key, valid_at, known_at). Секреты не пишутся (secrets_guard).
Без источника факт не принимается (как LongMemory). Физического удаления нет ни в одной функции (ретенция/GDPR-стирание — решение владельца, TODO owner).
"""
from __future__ import annotations
import sqlite3, threading
from pathlib import Path
from typing import Optional
from ..common import Hold, state_dir, sha256_text, now
from ..safety import secrets_guard

SCHEMA = """CREATE TABLE IF NOT EXISTS bt(
 id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL CHECK(kind IN ('assert','invalidate','restore')),
 key TEXT NOT NULL, value TEXT, source TEXT, source_sha TEXT, valid_from REAL, valid_to REAL, rec_time REAL NOT NULL,
 target INTEGER, reason TEXT, actor TEXT);
CREATE INDEX IF NOT EXISTS ix_bt_key ON bt(key,rec_time);
CREATE TRIGGER IF NOT EXISTS bt_no_update BEFORE UPDATE ON bt BEGIN SELECT RAISE(ABORT,'APPEND_ONLY'); END;
CREATE TRIGGER IF NOT EXISTS bt_no_delete BEFORE DELETE ON bt BEGIN SELECT RAISE(ABORT,'APPEND_ONLY'); END;"""


class BiTemporalMemory:
    def __init__(self, path=None):
        self.path = Path(path) if path else state_dir() / "memory_bitemporal.sqlite"
        self.db = sqlite3.connect(self.path, timeout=20, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.executescript(SCHEMA); self._lk = threading.Lock()

    def _ins(self, *a) -> int:
        with self._lk:
            cur = self.db.execute("INSERT INTO bt(kind,key,value,source,source_sha,valid_from,valid_to,rec_time,target,reason,actor) VALUES(?,?,?,?,?,?,?,?,?,?,?)", a)
            self.db.commit(); return cur.lastrowid

    def assert_fact(self, key: str, value: str, source: str, valid_from: Optional[float] = None, valid_to: Optional[float] = None,
                    source_sha: str = "", rec_time: Optional[float] = None) -> int:
        secrets_guard.assert_clean(value, "memory.bitemporal")
        if not source: raise Hold("BT_NEEDS_SOURCE")
        vf = now() if valid_from is None else valid_from
        if valid_to is not None and valid_to <= vf: raise Hold("BT_BAD_INTERVAL")
        return self._ins("assert", key, value, source, source_sha or sha256_text(value), vf, valid_to, now() if rec_time is None else rec_time, None, None, None)

    def forget(self, fact_id: int, reason: str, actor: str = "nox") -> int:
        """Мягкое забывание: факт перестаёт возвращаться из as_of/get, но остаётся в истории (include_invalid)."""
        if not reason: raise Hold("BT_FORGET_NEEDS_REASON")
        r = self.db.execute("SELECT kind,key FROM bt WHERE id=?", (fact_id,)).fetchone()
        if not r or r[0] != "assert": raise Hold("BT_TARGET_NOT_FACT")
        return self._ins("invalidate", r[1], None, None, None, None, None, now(), fact_id, reason[:300], actor)

    def restore(self, fact_id: int, reason: str, actor: str = "nox") -> int:
        r = self.db.execute("SELECT key FROM bt WHERE id=? AND kind='assert'", (fact_id,)).fetchone()
        if not r: raise Hold("BT_TARGET_NOT_FACT")
        return self._ins("restore", r[0], None, None, None, None, None, now(), fact_id, reason[:300], actor)

    def _invalid_at(self, fid: int, known_at: float) -> bool:
        ev = self.db.execute("SELECT kind FROM bt WHERE target=? AND rec_time<=? AND kind IN ('invalidate','restore') ORDER BY rec_time DESC, id DESC LIMIT 1", (fid, known_at)).fetchone()
        return bool(ev and ev[0] == "invalidate")

    def as_of(self, key: str, valid_at: Optional[float] = None, known_at: Optional[float] = None, include_invalid: bool = False):
        """Факт, верный на момент valid_at по знаниям на момент known_at. При пересечении выигрывает позже записанный."""
        va = now() if valid_at is None else valid_at; ka = float("inf") if known_at is None else known_at
        rows = self.db.execute("SELECT id,value,source,valid_from,valid_to,rec_time FROM bt WHERE kind='assert' AND key=? AND rec_time<=? "
                               "AND valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY rec_time DESC, id DESC", (key, ka, va, va)).fetchall()
        for fid, v, s, vf, vt, rt in rows:
            if include_invalid or not self._invalid_at(fid, ka if ka != float("inf") else now() + 1):
                return {"id": fid, "value": v, "source": s, "valid_from": vf, "valid_to": vt, "rec_time": rt}
        return None

    def get(self, key: str):
        return self.as_of(key)

    def history(self, key: str, include_invalid: bool = True) -> list:
        out = []
        for fid, v, s, vf, vt, rt in self.db.execute("SELECT id,value,source,valid_from,valid_to,rec_time FROM bt WHERE kind='assert' AND key=? ORDER BY id", (key,)):
            inv = self._invalid_at(fid, now() + 1)
            if include_invalid or not inv: out.append({"id": fid, "value": v, "valid_from": vf, "valid_to": vt, "rec_time": rt, "invalidated": inv})
        return out
