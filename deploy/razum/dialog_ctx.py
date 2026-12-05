# -*- coding: utf-8 -*-
"""Состояние диалога NOX (удержание контекста). История append-only (префикс сообщений не меняется между ходами -> KV-кэш),
скользящая сводка старого, закреплённые условия (поправки применяются сразу). RAM всегда; диск (state/dialog/<sid>.json) — только при
state/memory_consent или NOX_MEM_WRITE=1 (тот же гейт, что у M-памяти). Оригиналы при сворачивании не теряются (архив jsonl, под тем же гейтом). stdlib."""
import concurrent.futures, json, os, re, threading, time

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
_lock = threading.RLock()
_S = {}   # sid -> Dialog
_COMPACT_POOL = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix='nox-context')
_COMPACT_SLOTS = threading.BoundedSemaphore(32)

def _cc():
    try:
        import answer_style; return answer_style.cfg().get("context") or {}
    except Exception: return {}
def persist_ok():
    return os.environ.get("NOX_MEM_WRITE") == "1" or os.path.exists(STATE + "/memory_consent")

class Dialog:
    def __init__(self, sid):
        self.sid = sid; self.turns = []; self.summary = ""; self.pins = []; self.sources = []; self.n = 0; self.ts = time.time()
        self.lock = threading.RLock(); self._compacting = False; self._compression_lock = threading.Lock(); self._load()
    # ---- диск ----
    def _path(self): return STATE + "/dialog/" + self.sid + ".json"
    def _load(self):
        if not persist_ok(): return
        try:
            with open(self._path(), encoding="utf-8") as f: d = json.load(f)
            self.turns, self.summary, self.pins, self.sources, self.n = d.get("turns", []), d.get("summary", ""), d.get("pins", []), d.get("sources", []), d.get("n", 0)
        except Exception: pass
    def _save(self):
        if not persist_ok(): return
        try:
            os.makedirs(STATE + "/dialog", exist_ok=True); t = self._path() + ".tmp"
            with open(t, "w", encoding="utf-8") as f:
                json.dump({"turns": self.turns, "summary": self.summary, "pins": self.pins, "sources": self.sources[-30:], "n": self.n, "ts": time.time()}, f, ensure_ascii=False)
            os.replace(t, self._path())
        except Exception: pass
    def _archive(self, rows):
        if not rows or not persist_ok(): return
        try:
            os.makedirs(STATE + "/dialog", exist_ok=True)
            with open(STATE + "/dialog/" + self.sid + ".archive.jsonl", "a", encoding="utf-8") as f:
                for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        except Exception: pass
    # ---- API ----
    def pin(self, text):
        with self.lock:
            text = text.strip()
            if text and text not in self.pins:
                self.pins.append(text); self.pins = self.pins[-int(_cc().get("pin_max", 12)):]; self._save()
    def add_turn(self, q, a, meta=None):
        cc = _cc(); mt = int(cc.get("max_turn_chars", 1800))
        with self.lock:
            self.n += 1; self.ts = time.time()
            self.turns.append({"q": q[:mt], "a": a[:mt], "ts": self.ts, "meta": meta or {}})
            for s in (meta or {}).get("sources") or []:
                if s.get("url") and all(s["url"] != x.get("url") for x in self.sources): self.sources.append(s)
            self._save()
            need = len(self.turns) > int(cc.get("keep_turns", 8)) or sum(len(t["q"]) + len(t["a"]) for t in self.turns) > int(cc.get("max_history_chars", 9000))
        if need:
            self._schedule_compression()

    def _schedule_compression(self):
        # At most one outstanding compaction per session, bounded globally.
        with self.lock:
            if self._compacting or not _COMPACT_SLOTS.acquire(blocking=False):
                return False
            self._compacting = True
        def run():
            try:
                self.compress()
            finally:
                with self.lock:
                    self._compacting = False
                _COMPACT_SLOTS.release()
        try:
            _COMPACT_POOL.submit(run)
        except RuntimeError:
            with self.lock:
                self._compacting = False
            _COMPACT_SLOTS.release()
            return False
        return True
    def last_user(self, k=2):
        with self.lock: return [t["q"] for t in self.turns[-k:]]
    def messages(self, cc=None):
        """Сводка + последние ходы как сообщения user/assistant (append-only: старые ходы уходят только пачкой в сводку)."""
        cc = cc or _cc(); out = []
        with self.lock:
            if self.summary:
                out.append({"role": "user", "content": "[Сводка предыдущей части диалога]\n" + self.summary})
                out.append({"role": "assistant", "content": "Принято, учитываю."})
            for t in self.turns:
                out.append({"role": "user", "content": t["q"]}); out.append({"role": "assistant", "content": t["a"]})
        return out
    def compress(self, ask_fn=None):
        # Explicit compaction callers share the same per-dialog serialization.
        if not self._compression_lock.acquire(blocking=False):
            return False
        try:
            return self._compress_once(ask_fn)
        finally:
            self._compression_lock.release()

    def _compress_once(self, ask_fn=None):
        """Сворачивает старые ходы (оставляет последние keep_turns//2) в сводку. LLM (тело) -> иначе экстрактивно. Оригиналы в архив."""
        cc = _cc()
        with self.lock:
            keep = max(2, int(cc.get("keep_turns", 8)) // 2)
            if len(self.turns) <= keep: return False
            old, self.turns = self.turns[:-keep], self.turns[-keep:]
            prev = self.summary
        self._archive([dict(t, sid=self.sid) for t in old])
        text = "\n".join(("Пользователь: " + t["q"] + "\nNOX: " + t["a"]) for t in old)
        lim = int(cc.get("summary_max_chars", 1600)); s = None
        try:
            if ask_fn is None:
                from common import ask as ask_fn
            s = ask_fn("body", [{"role": "system", "content": cc.get("summary_instruction", "Сожми диалог.")},
                                {"role": "user", "content": ("Прежняя сводка:\n" + prev + "\n\n" if prev else "") + "Новые реплики:\n" + text[:7000]}], 500, 0.2, 60)
        except Exception: s = None
        if not s:   # экстрактивный откат: первая фраза каждой реплики пользователя + ответа
            def first(x): return re.split(r"(?<=[.!?])\s", x.strip(), maxsplit=1)[0][:160]
            s = ((prev + "\n") if prev else "") + "\n".join("- " + first(t["q"]) + " -> " + first(t["a"]) for t in old)
        with self.lock:
            self.summary = s.strip()[-lim:] if len(s) > lim else s.strip(); self._save()
        return True

def get(sid):
    """Диалог по id (создаётся при первом обращении). LRU по sessions_max и TTL."""
    cc = _cc()
    with _lock:
        now = time.time(); ttl = float(cc.get("session_ttl_s", 86400))
        for k in [k for k, d in _S.items() if now - d.ts > ttl]: _S.pop(k, None)
        d = _S.get(sid)
        if d is None:
            if len(_S) >= int(cc.get("sessions_max", 64)):
                _S.pop(min(_S, key=lambda k: _S[k].ts), None)
            d = _S[sid] = Dialog(sid)
        return d
def snapshot(sid):
    d = get(sid)
    with d.lock:
        return {"sid": sid, "summary": d.summary, "pins": list(d.pins), "turns": [dict(t) for t in d.turns], "sources": list(d.sources), "n": d.n}
def reset(sid=None):
    with _lock:
        if sid is None: _S.clear()
        else: _S.pop(sid, None)

