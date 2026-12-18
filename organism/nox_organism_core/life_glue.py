"""Glue для nox_life (без отдельной службы): daemon-поток тика 30 с внутри процесса life. organism=off (файл soul/ORGANISM_OFF или env NOX_ORGANISM=off) -> оси замирают, ничего не публикуется.
Вызывается одной защищённой строкой из life.tick() (install.sh добавляет её с бэкапом)."""
import threading, os, time
_started = False; _org = None

def _off(p): return os.environ.get("NOX_ORGANISM") == "off" or os.path.exists(p.o("ORGANISM_OFF"))

def start():
    global _started, _org
    if _started: return
    _started = True
    from .hooks import Organism
    from .common import msk_phase
    _org = Organism()
    def loop():
        while True:
            try:
                if not _off(_org.p):
                    _org.on_tick()
                    if msk_phase() == "ночь_сон": _org.on_sleep()
            except Exception as e:
                try:
                    from .common import jappend, now; jappend(_org.p.o("errors.jsonl"), {"ts": now(), "err": repr(e)[:300]})
                except Exception: pass
            time.sleep(30)
    threading.Thread(target=loop, daemon=True, name="nox_organism").start()

def organism():
    return _org
