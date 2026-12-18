"""glue — вызов из life.tick() (одна защищённая строка). Не чаще раза в 15 мин, в daemon-потоке, не блокирует тик.
Выкл.: файл soul/MIND_OFF или soul/ORGANISM_OFF или env NOX_MIND=off. Режим: soul/MIND_MODE = dry|live."""
import os, threading, time
_busy = False; _last = 0.0
def tick_hook():
    global _busy, _last
    from ..common import Paths
    p = Paths()
    if os.environ.get("NOX_MIND") == "off" or os.path.exists(p.o("MIND_OFF")) or os.path.exists(p.o("ORGANISM_OFF")): return
    if _busy or time.time() - _last < 900 or os.path.exists(p.stop): return
    _busy = True; _last = time.time()
    def w():
        global _busy
        try:
            from .cycle import run_cycle; run_cycle(p)
        except Exception as e:
            try:
                from ..common import jappend, now; jappend(p.o("errors.jsonl"), {"ts": now(), "err": "mind:" + repr(e)[:300]})
            except Exception: pass
        finally: _busy = False
    threading.Thread(target=w, daemon=True, name="nox_mind").start()
