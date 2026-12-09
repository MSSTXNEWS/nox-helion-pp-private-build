"""S03 — ЕДИНАЯ память NOX; LONG / WORKING / TASK — её ТРИ ПРЕДСТАВЛЕНИЯ (VIEWS), не отдельные БД (CAN-LOOP-015/MECH-121; ONECANON EVO-C03-01: «три представления одной памяти, без второй БД; один writer и идентичный readback»). Готовность: TL1 (клон).
Гарантии (проверяются тестами tests/test_wave7_s03.py):
 * ОДНА БД (state/s03.sqlite), ОДИН writer: все записи — только S03._write под file_lock("s03"); триггеры БД запрещают UPDATE/DELETE (append-only, физического удаления нет); вытеснение/приёмка/закрытие — служебные CTRL-записи;
 * ИДЕНТИЧНЫЙ readback: после вставки строка читается и сверяется по row_sha, расхождение = Hold S03_READBACK_MISMATCH; секреты не пишутся (secrets_guard в единственной точке записи);
 * LONG = долговременные доказательные факты (источник обязателен, правка = новая версия supersedes); WORKING = рабочий контекст сессии (границы по числу/символам, TTL, pin; вытесняется CTRL-записью);
   TASK = изолированная память одной задачи (архив при закрытии);
 * КОНСОЛИДАЦИЯ (сон, EVO-C03-10 / MIC-008 ночной replay): в LONG из WORKING переходят ТОЛЬКО эпизоды с приёмкой COMBANK (квитанция из журнала, проверяется по хеш-цепи; проверяющий != автор) — иначе остаются в pending;
   COMBANK/JUDGE здесь не создаются: S03 только проверяет существующую квитанцию журнала. Конкурирующих систем памяти нет: View из другого S03 в consolidate = Hold.
Не делает: не удаляет, не шифрует, не синхронизирует между устройствами (MECH-MEM-CONT — отдельно), не подменяет ретривер (hybrid.py)."""
from __future__ import annotations
import json, sqlite3, threading, time, uuid
from collections import OrderedDict
from pathlib import Path
from typing import Optional
from ..common import Hold, state_dir, sha256_text, file_lock
from ..safety import secrets_guard, journal
from . import sensitive

VIEWS = ("LONG", "WORKING", "TASK", "CTRL")
SCHEMA = """CREATE TABLE IF NOT EXISTS records(
 id INTEGER PRIMARY KEY AUTOINCREMENT, view TEXT NOT NULL CHECK(view IN ('LONG','WORKING','TASK','CTRL')), scope TEXT NOT NULL DEFAULT '', key TEXT NOT NULL, value TEXT NOT NULL,
 source TEXT NOT NULL DEFAULT '', source_sha TEXT NOT NULL DEFAULT '', ts REAL NOT NULL, supersedes INTEGER, ref INTEGER, verified INTEGER NOT NULL DEFAULT 0, pin INTEGER NOT NULL DEFAULT 0,
 actor TEXT NOT NULL DEFAULT 'nox', meta TEXT NOT NULL DEFAULT '{}', row_sha TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_vk ON records(view, scope, key, id);
CREATE INDEX IF NOT EXISTS ix_ref ON records(ref);
CREATE TRIGGER IF NOT EXISTS no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT, 'S03_APPEND_ONLY'); END;
CREATE TRIGGER IF NOT EXISTS no_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT, 'S03_APPEND_ONLY'); END;"""
_OPEN: dict = {}
_OG = threading.Lock()
_COLS = "id,view,scope,key,value,source,source_sha,ts,supersedes,ref,verified,pin,actor,meta,row_sha"


def _rsha(view, scope, key, value, source, source_sha, ts, supersedes, ref, verified, pin, actor, meta) -> str:
    return sha256_text(json.dumps([view, scope, key, value, source, source_sha, ts, supersedes, ref, int(verified), int(pin), actor, meta], ensure_ascii=False))


class S03:
    def __init__(self, path=None):
        self.path = Path(path) if path else state_dir() / "s03.sqlite"
        self.db = sqlite3.connect(self.path, timeout=20, check_same_thread=False, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.executescript(SCHEMA); self.writes = 0
    @classmethod
    def open(cls, path=None) -> "S03":
        p = str(Path(path) if path else state_dir() / "s03.sqlite")
        with _OG:
            if p not in _OPEN: _OPEN[p] = cls(p)
            return _OPEN[p]

    # ---- ЕДИНСТВЕННАЯ точка записи ----
    def _write(self, view: str, key: str, value: str, scope: str = "", source: str = "", source_sha: str = "", supersedes=None, ref=None, verified=False, pin=False, actor="nox", meta=None) -> int:
        if view not in VIEWS: raise Hold("S03_BAD_VIEW")
        if view != "CTRL": secrets_guard.assert_clean(f"{key}\n{value}", "memory.s03." + view.lower()); sensitive.assert_not_sensitive(f"{key}\n{value}", "s03." + view.lower())
        m = json.dumps(meta or {}, sort_keys=True, ensure_ascii=False); ts = time.time(); value = str(value)
        sha = _rsha(view, scope, key, value, source, source_sha, ts, supersedes, ref, verified, pin, actor, m)
        with file_lock("s03"):
            cur = self.db.execute("INSERT INTO records(view,scope,key,value,source,source_sha,ts,supersedes,ref,verified,pin,actor,meta,row_sha) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                  (view, scope, key, value, source, source_sha, ts, supersedes, ref, int(verified), int(pin), actor, m, sha))
            rid = cur.lastrowid; r = self.db.execute(f"SELECT {_COLS} FROM records WHERE id=?", (rid,)).fetchone(); self.writes += 1
        if r is None or _rsha(*r[1:14]) != sha or r[14] != sha: raise Hold("S03_READBACK_MISMATCH")            # идентичный readback
        return rid

    # ---- чтение ----
    def row(self, rid: int) -> Optional[dict]:
        r = self.db.execute(f"SELECT {_COLS} FROM records WHERE id=?", (rid,)).fetchone()
        return dict(zip(_COLS.split(","), r)) if r else None
    def latest(self, view: str, key: str, scope: str = "") -> Optional[dict]:
        r = self.db.execute(f"SELECT {_COLS} FROM records WHERE view=? AND scope=? AND key=? ORDER BY id DESC LIMIT 1", (view, scope, key)).fetchone()
        return dict(zip(_COLS.split(","), r)) if r else None
    def rows(self, view: str, scope: Optional[str] = None) -> list:
        q, a = f"SELECT {_COLS} FROM records WHERE view=?", [view]
        if scope is not None: q += " AND scope=?"; a.append(scope)
        return [dict(zip(_COLS.split(","), r)) for r in self.db.execute(q + " ORDER BY id", a)]
    def count(self, view: str) -> int: return int(self.db.execute("SELECT COUNT(*) FROM records WHERE view=?", (view,)).fetchone()[0])
    def integrity(self) -> dict:
        bad = [r["id"] for r in (dict(zip(_COLS.split(","), x)) for x in self.db.execute(f"SELECT {_COLS} FROM records")) if _rsha(*[r[k] for k in _COLS.split(",")[1:14]]) != r["row_sha"]]
        return {"ok": not bad, "bad_ids": bad[:20], "records": int(self.db.execute("SELECT COUNT(*) FROM records").fetchone()[0])}

    # ---- приёмка COMBANK (EVO-C03-10) ----
    def accept(self, rec_id: int, receipt: dict) -> int:
        """Приёмка эпизода по КВИТАНЦИИ COMBANK из журнала (nox.safety.journal.combank_receipt). Проверяется: запись журнала с этим hash существует, kind=COMBANK, есть verifier и evidence_sha, verifier != автор записи."""
        rec = self.row(rec_id)
        if not rec or rec["view"] not in ("WORKING", "TASK", "LONG"): raise Hold("S03_ACCEPT_UNKNOWN_RECORD")
        f = (receipt or {}).get("fields") or {}; h = (receipt or {}).get("hash")
        if (receipt or {}).get("kind") != "COMBANK" or not f.get("verifier") or not f.get("evidence_sha") or not h: raise Hold("S03_ACCEPT_NOT_COMBANK_RECEIPT")
        if f["verifier"] == rec["actor"]: raise Hold("S03_ACCEPT_AUTHOR_IS_VERIFIER")                 # автор != проверяющий
        if not _journal_has(h): raise Hold("S03_ACCEPT_RECEIPT_NOT_IN_JOURNAL")
        return self._write("CTRL", "ACCEPT", "", ref=rec_id, actor="s03", meta={"receipt": h, "verifier": f["verifier"], "evidence_sha": f["evidence_sha"]})
    def accepted(self, rec_id: int) -> bool:
        return self.db.execute("SELECT 1 FROM records WHERE view='CTRL' AND key='ACCEPT' AND ref=? LIMIT 1", (rec_id,)).fetchone() is not None


def _journal_has(h: str) -> bool:
    p = journal._path()
    if not p.exists(): return False
    for line in p.read_text(encoding="utf-8").splitlines():
        try: r = json.loads(line)
        except ValueError: continue
        if r.get("hash") == h and r.get("kind") == "COMBANK": return True
    return False


class LongView:
    """LONG: долговременные доказательные факты. Источник обязателен; правка = новая версия."""
    def __init__(self, s03: Optional[S03] = None, path=None): self.s03 = s03 or S03.open(path)
    def put(self, key: str, value: str, source: str, source_sha: str = "", verified: bool = False, actor: str = "nox") -> int:
        if not source: raise Hold("LONG_NEEDS_SOURCE")
        prev = self.s03.latest("LONG", key)
        return self.s03._write("LONG", key, value, source=source, source_sha=source_sha or sha256_text(str(value)), supersedes=prev["id"] if prev else None, verified=verified, actor=actor)
    def get(self, key: str):
        r = self.s03.latest("LONG", key); return {"value": r["value"], "source": r["source"], "verified": bool(r["verified"])} if r else None
    def history(self, key: str) -> list:
        return [(r["id"], r["value"], r["ts"], r["supersedes"]) for r in self.s03.rows("LONG") if r["key"] == key]
    def count(self) -> int: return self.s03.count("LONG")


class WorkingView:
    """WORKING: рабочий контекст сессии (scope=session). Границы/TTL/pin как раньше; вытеснение = CTRL-запись (данные не удаляются)."""
    def __init__(self, s03: Optional[S03] = None, max_items: int = 256, max_chars: int = 200_000, ttl: float = 3600, session: Optional[str] = None, path=None):
        self.s03, self.max_items, self.max_chars, self.ttl = s03 or S03.open(path), max_items, max_chars, ttl; self.session = session or ("w-" + uuid.uuid4().hex[:12])
        self._d: "OrderedDict[str, dict]" = OrderedDict(); self._load()
    def _load(self) -> None:
        ev = {r["ref"] for r in self.s03.rows("CTRL") if r["key"] == "EVICT"}
        for r in self.s03.rows("WORKING", self.session):
            if r["id"] in ev: self._d.pop(r["key"], None); continue
            self._d[r["key"]] = {"value": r["value"], "source": r["source"], "verified": bool(r["verified"]), "pin": bool(r["pin"]), "ts": r["ts"], "rid": r["id"], "actor": r["actor"]}
            self._d.move_to_end(r["key"])
    def put(self, key: str, value: str, source: str = "", verified: bool = False, pin: bool = False, actor: str = "nox") -> int:
        rid = self.s03._write("WORKING", key, value, scope=self.session, source=source, verified=verified, pin=pin, actor=actor)
        old = self._d.get(key); self._d[key] = {"value": value, "source": source, "verified": verified, "pin": pin, "ts": time.time(), "rid": rid, "actor": actor}
        if old: self.s03._write("CTRL", "EVICT", "", ref=old["rid"], actor="s03", meta={"why": "superseded"})
        self._d.move_to_end(key); self._evict(); return rid
    def get(self, key):
        e = self._d.get(key)
        if e and time.time() - e["ts"] <= self.ttl: self._d.move_to_end(key); return e["value"]
        return None
    def _chars(self): return sum(len(e["value"]) for e in self._d.values())
    def _evict(self):
        now = time.time()
        def drop(k, why): self.s03._write("CTRL", "EVICT", "", ref=self._d[k]["rid"], actor="s03", meta={"why": why}); del self._d[k]
        for k in [k for k, e in self._d.items() if now - e["ts"] > self.ttl and not e["pin"]]: drop(k, "ttl")
        while len(self._d) > self.max_items or self._chars() > self.max_chars:
            victim = next((k for k, e in self._d.items() if not e["pin"]), None)
            if victim is None: raise Hold("WORKING_FULL_ALL_PINNED")
            drop(victim, "capacity")
    def accept(self, key: str, receipt: dict) -> int:
        e = self._d.get(key)
        if not e: raise Hold("S03_ACCEPT_UNKNOWN_KEY")
        return self.s03.accept(e["rid"], receipt)
    def pending_acceptance(self) -> list:
        return sorted(k for k, e in self._d.items() if e["verified"] and e["source"] and not self.s03.accepted(e["rid"]))
    def consolidate(self, long: LongView) -> int:
        """Сон/ночной replay (EVO-C03-10): в LONG — ТОЛЬКО verified+источник+приёмка COMBANK. Остальное остаётся (pending_acceptance())."""
        if getattr(long, "s03", None) is not self.s03: raise Hold("S03_VIEW_FROM_ANOTHER_MEMORY")
        n = 0
        for k, e in list(self._d.items()):
            if e["verified"] and e["source"] and self.s03.accepted(e["rid"]): long.put(k, e["value"], e["source"], verified=True, actor=e.get("actor", "nox")); n += 1
        return n


class TaskView:
    """TASK: изолированная память одной задачи (scope=task_id); при закрытии — архивная CTRL-запись + JSON-экспорт (источник правды — S03)."""
    def __init__(self, task_id: str, s03: Optional[S03] = None, path=None):
        self.task_id, self.s03, self.opened = task_id, s03 or S03.open(path), time.time(); self.items: list = []
        for r in self.s03.rows("TASK", task_id): self.items.append({"ts": r["ts"], "kind": r["key"], "text": r["value"], **json.loads(r["meta"])})
    def note(self, kind: str, text: str, **meta):
        text = text[:4000]; self.s03._write("TASK", kind, text, scope=self.task_id, meta=meta); self.items.append({"ts": time.time(), "kind": kind, "text": text, **meta})
    def close(self, outcome: str) -> str:
        from ..common import atomic_write_json
        self.s03._write("CTRL", "TASK_CLOSED", outcome, scope=self.task_id, actor="s03")
        p = state_dir() / "task_memory" / f"{self.task_id}.json"
        atomic_write_json(p, {"task_id": self.task_id, "outcome": outcome, "opened": self.opened, "closed": time.time(), "items": self.items}); return str(p)
