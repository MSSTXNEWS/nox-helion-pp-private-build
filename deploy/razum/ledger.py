# -*- coding: utf-8 -*-
"""NX10-B13-01/02/03 (канон v10): ключ операции + квитанция, идемпотентный повтор после сбоя в 4 точках, потерянный ответ,
неизвестный внешний исход. Только stdlib (sqlite3). Артефакт пишется атомарно (tmp+rename) под именем-SHA; фиксация записи, бизнес-эффект
и квитанция — ОДНА транзакция SQLite => после рестарта «подтверждено» == «есть артефакт с тем же SHA + один эффект».
Внешний эффект без дедупликации: после вызова состояние UNKNOWN -> на сверку (reconcile), слепой повтор запрещён."""
import hashlib, json, os, sqlite3

class Crash(Exception): pass
POINTS = ("before_artifact", "after_artifact", "after_commit", "after_reply")

def sha(b): return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()

class OpLedger:
    def __init__(self, root):
        self.root = root; os.makedirs(root + "/artifacts", exist_ok=True)
        self.db = sqlite3.connect(root + "/ledger.db", isolation_level=None)
        self.db.executescript("""CREATE TABLE IF NOT EXISTS ops(key TEXT PRIMARY KEY, state TEXT, sha TEXT, receipt_id TEXT, payload_sha TEXT);
            CREATE TABLE IF NOT EXISTS effects(key TEXT PRIMARY KEY, n INTEGER);
            CREATE TABLE IF NOT EXISTS acks(key TEXT, receipt_id TEXT, sha TEXT);
            CREATE TABLE IF NOT EXISTS reconcile(key TEXT PRIMARY KEY, why TEXT, status TEXT);""")
    def close(self): self.db.close()
    # --- чтение -------------------------------------------------------------------------------------------------
    def lookup(self, key):
        r = self.db.execute("SELECT state,sha,receipt_id FROM ops WHERE key=?", (key,)).fetchone()
        return {"key": key, "state": r[0], "sha": r[1], "receipt_id": r[2]} if r else None
    def effect_count(self, key=None):
        q = "SELECT COALESCE(SUM(n),0) FROM effects" + (" WHERE key=?" if key else "")
        return self.db.execute(q, (key,) if key else ()).fetchone()[0]
    def verify(self, key):
        """Проверка не по таблице очереди, а по артефакту на диске: перехеширование == записанный SHA."""
        r = self.lookup(key)
        if not r or r["state"] != "COMMITTED": return False
        p = f"{self.root}/artifacts/{r['sha']}"
        return os.path.exists(p) and sha(open(p, "rb").read()) == r["sha"]
    # --- запись -------------------------------------------------------------------------------------------------
    def run(self, key, payload, crash_at=None, reply=None):
        """Идемпотентно по key. payload — bytes/str результата. crash_at ∈ POINTS: имитирует падение процесса в точке.
        Возвращает квитанцию {key,state,sha,receipt_id,replay}. reply(receipt) — доставка клиенту (может бросить)."""
        def at(p):
            if crash_at == p: raise Crash(p)
        prev = self.lookup(key); data = payload if isinstance(payload, bytes) else payload.encode(); psha = sha(data)
        if prev and prev["state"] == "COMMITTED":
            if self.db.execute("SELECT payload_sha FROM ops WHERE key=?", (key,)).fetchone()[0] != psha:
                return dict(prev, state="CONFLICT", why="тот же ключ с другим содержимым")
            return self._reply(dict(prev, replay=True), reply, at, first=False)
        if prev and prev["state"] == "UNKNOWN":
            return dict(prev, why="неизвестный внешний исход: ждёт сверки, повтор запрещён", replay=True)
        at("before_artifact")
        path = f"{self.root}/artifacts/{psha}"
        if not os.path.exists(path):                                  # повтор после сбоя: артефакт уже мог быть записан
            with open(path + ".tmp", "wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
            os.replace(path + ".tmp", path)
        at("after_artifact")
        rid = "R-" + sha(key + psha)[:12]
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("INSERT OR IGNORE INTO ops(key,state,sha,receipt_id,payload_sha) VALUES(?,?,?,?,?)", (key, "COMMITTED", psha, rid, psha))
            self.db.execute("INSERT OR IGNORE INTO effects(key,n) VALUES(?,1)", (key,))      # бизнес-эффект: ровно один на ключ
            self.db.execute("COMMIT")
        except Exception:
            self.db.execute("ROLLBACK"); raise
        at("after_commit")
        return self._reply({"key": key, "state": "COMMITTED", "sha": psha, "receipt_id": rid, "replay": False}, reply, at, first=True)
    def _reply(self, rc, reply, at, first):
        if reply: reply(rc)                                            # клиент мог не получить: повтор вернёт ту же квитанцию
        self.db.execute("INSERT INTO acks(key,receipt_id,sha) VALUES(?,?,?)", (rc["key"], rc["receipt_id"], rc["sha"]))
        at("after_reply"); return rc
    def acks(self): return self.db.execute("SELECT key,receipt_id,sha FROM acks").fetchall()
    # --- внешний эффект без дедупликации ---------------------------------------------------------------------
    def run_external(self, key, call, crash_after_call=False):
        """call() — необратимый внешний вызов без идемпотентного ключа на той стороне. Намерение пишется ДО вызова как UNKNOWN;
        итог фиксируется после. Падение между -> остаётся UNKNOWN -> reconcile; повторный вызов call() не делается."""
        prev = self.lookup(key)
        if prev: return dict(prev, replay=True)
        self.db.execute("INSERT INTO ops(key,state,sha,receipt_id,payload_sha) VALUES(?,?,?,?,?)", (key, "UNKNOWN", None, None, None))
        self.db.execute("INSERT OR REPLACE INTO reconcile(key,why,status) VALUES(?,?,?)", (key, "внешний эффект без дедупликации: исход не подтверждён", "open"))
        res = call()
        if crash_after_call: raise Crash("after_external_call")
        rid = "R-" + sha(key + json.dumps(res, sort_keys=True, default=str))[:12]
        self.db.execute("UPDATE ops SET state='COMMITTED', sha=?, receipt_id=?, payload_sha=? WHERE key=?", (sha(json.dumps(res, sort_keys=True, default=str)), rid, "ext", key))
        self.db.execute("UPDATE reconcile SET status='closed' WHERE key=?", (key,))
        return self.lookup(key)
    def pending_reconcile(self): return [r[0] for r in self.db.execute("SELECT key FROM reconcile WHERE status='open'")]
    def reconcile(self, key, observed_effect_happened):
        """Сверка с фактом на внешней стороне. Исход доказан -> COMMITTED/ABSENT; недоказан -> остаётся на сверке."""
        if observed_effect_happened is None: return {"key": key, "state": "UNKNOWN", "why": "исход недоказан, остаётся на сверке"}
        st = "COMMITTED" if observed_effect_happened else "ABSENT"
        self.db.execute("UPDATE ops SET state=? WHERE key=?", (st, key)); self.db.execute("UPDATE reconcile SET status='closed' WHERE key=?", (key,))
        return {"key": key, "state": st}

# ---- B13 (родитель), офлайн-доводка: проверка после рестарта и реальный файловый эффект под ключом ---------------------------------------
def _recover(self):
    """После рестарта: каждая COMMITTED-запись сверяется по хешу артефакта на диске; UNKNOWN уходит на сверку; расхождение -> CORRUPT (слепого повтора нет)."""
    rows = self.db.execute("SELECT key,state,sha,payload_sha FROM ops").fetchall(); rep = {"ok": [], "corrupt": [], "unknown": []}
    for k, st, h, ps in rows:
        if st == "COMMITTED" and h and ps != "ext":      # внешний эффект: артефакта нет, сверка — по reconcile
            (rep["ok"] if self.verify(k) else rep["corrupt"]).append(k)
        elif st == "UNKNOWN": rep["unknown"].append(k)
    return rep

def _write_file(self, key, dest, data):
    """Реальный побочный эффект сервиса (запись файла) под ключом операции: повтор после сбоя не создаёт второй эффект, итог сверяется по хешу dest."""
    rc = self.run(key, data)
    if rc.get("state") == "CONFLICT": return rc
    d = data if isinstance(data, bytes) else data.encode()
    if not (os.path.exists(dest) and sha(open(dest, "rb").read()) == sha(d)):
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest + ".tmp", "wb") as f: f.write(d); f.flush(); os.fsync(f.fileno())
        os.replace(dest + ".tmp", dest)
    return dict(rc, dest=dest, dest_verified=sha(open(dest, "rb").read()) == rc["sha"])

OpLedger.recover = _recover; OpLedger.write_file = _write_file
