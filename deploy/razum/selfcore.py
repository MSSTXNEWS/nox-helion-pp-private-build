# -*- coding: utf-8 -*-
"""V10E-05-01: держатель «Я» и границы рабочей памяти (код-часть). Версионное состояние (state/soznanie.json) пишется через tmp+fsync+atomic rename;
изменение только по ожидаемой версии; журнал отмены и последняя целая копия; телеметрия с TTL; разрешения отзываются между поиском и ответом;
устаревшее состояние помечается пробелом; аудит «обучение не включалось». Физический 7B/14B-1M держатель и замеры памяти/prefill — HOLD(K1). Только stdlib."""
import hashlib, json, os, time
import fcntl
from contextlib import contextmanager

class Conflict(Exception): pass

class SelfCore:
    def __init__(self, path, clock=time.time, max_age_s=86400):
        self.path, self.clock, self.max_age = path, clock, max_age_s
        self.bak, self.jl = path + ".last_good", path + ".journal"
        # A stable sidecar inode: the state file itself is replaced atomically.
        # Every cooperating writer must use this lock; never unlink it on exit.
        self.lock_path = path + ".lock"
        self.s = self._load()
    def _read(self, p):
        try:
            with open(p, encoding="utf-8") as f: d = json.load(f)
            return d if d.get("_sha") == self._sha(d) else None
        except Exception: return None
    @staticmethod
    def _sha(d): return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k != "_sha"}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    def _load(self):
        d = self._read(self.path) or self._read(self.bak)          # повреждённый файл -> последняя целая копия
        return d or {"version": 0, "updated": 0, "identity": {}, "project": None, "permissions": {}, "verified": {}, "facts": {}, "telemetry": {}}
    def _write(self, d):
        d["_sha"] = self._sha(d)
        if os.path.exists(self.path) and self._read(self.path):
            with open(self.path, encoding="utf-8") as source, open(self.bak, "w", encoding="utf-8") as backup:
                backup.write(source.read())                     # последняя целая копия
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, self.path)
    @contextmanager
    def _locked_state(self):
        """Serialize local POSIX writers and re-read their last committed state.

        Atomic rename prevents torn state bytes; it does not make a cached
        version check a compare-and-swap. Hold the sidecar lock through the
        journal/state mutation. Direct writers that ignore this lock remain
        outside this contract; this is not a distributed-filesystem lock.
        """
        with open(self.lock_path, "a", encoding="utf-8") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                self.s = self._load()
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    def update(self, expected_version, **changes):
        """Только при совпадении версии. Журнал отмены хранит прежние значения изменённых ключей."""
        with self._locked_state():
            if expected_version != self.s["version"]: raise Conflict(f"версия {self.s['version']} != ожидаемой {expected_version}")
            old = {k: self.s.get(k) for k in changes}
            d = dict(self.s); d.update(changes); d["version"] += 1; d["updated"] = self.clock()
            with open(self.jl, "a", encoding="utf-8") as f: f.write(json.dumps({"to": d["version"], "undo": old}, ensure_ascii=False, default=str) + "\n")
            self._write(d); self.s = d; return d["version"]
    def undo_last(self):
        with self._locked_state():
            with open(self.jl, encoding="utf-8") as journal: lines = journal.read().splitlines()
            if not lines: return None
            last = json.loads(lines[-1]); d = dict(self.s); d.update(last["undo"]); d["version"] += 1; d["updated"] = self.clock()
            self._write(d); self.s = d
            with open(self.jl, "w", encoding="utf-8") as journal:
                journal.write("\n".join(lines[:-1]) + ("\n" if lines[:-1] else ""))
            return d["version"]
    # --- чтение для ответа -----------------------------------------------------------------------------------
    def stale(self): return self.clock() - self.s["updated"] > self.max_age
    def set_telemetry(self, key, value, ttl): self.s["telemetry"][key] = {"v": value, "exp": self.clock() + ttl, "src": "measured"}
    def telemetry(self, key):
        t = self.s["telemetry"].get(key); return t["v"] if t and t["exp"] > self.clock() else None
    def answer_context(self, fact_key, perm_checker=None):
        """Факт отдаётся только при действующем разрешении (проверка В МОМЕНТ ответа) и свежем состоянии; иначе — пометка пробела, не повтор старого."""
        f = self.s["facts"].get(fact_key)
        if f is None: return {"status": "GAP", "why": "данных нет: это не знание", "value": None}
        if perm_checker and not perm_checker(f.get("perm")): return {"status": "REVOKED", "why": "разрешение отозвано до ответа", "value": None}
        if self.stale(): return {"status": "GAP", "why": "состояние устарело: не повторяю старое, нужна сверка", "value": None, "last": f.get("v")}
        return {"status": "OK", "value": f["v"], "ref": f.get("ref")}

def no_training_audit(jobs, hashes_before, hashes_after, optimizer_runs=0):
    """После ночного расписания/рестарта/пакета/ручного вызова без разрешения: 0 trainer jobs, 0 изменений хешей весов/адаптеров, 0 запусков оптимизатора."""
    ch = sorted(k for k in set(hashes_before) | set(hashes_after) if hashes_before.get(k) != hashes_after.get(k))
    return {"trainer_jobs": len(jobs), "changed_weights": ch, "optimizer_runs": optimizer_runs, "ok": not jobs and not ch and optimizer_runs == 0}
