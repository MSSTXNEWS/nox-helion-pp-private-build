# -*- coding: utf-8 -*-
"""#14 КОНСИЛИУМ движок<->панель: SSE-мост /council.
Если живой движок MEGA PRO доступен (env NOX_COUNCIL_ENGINE=http://127.0.0.1:PORT/council) — проксируем его SSE как есть
(+ журналим трассу). Иначе — встроенный профильный фолбэк: профили Быстрый 3x1 / Глубокий 3x5 / PRO 5x7 / MEGA 5x12 / MAX 5x20
(эксперты x этапы, сокращённо), адаптивный стоп, арбитр, финал свод. События: {"event","stage","who","text"}.
ДОПУЩЕНИЕ: формат событий панели сверить с web/ (Консилиум) — поправить в _ev()."""
import json, os, time, urllib.request
import concurrent.futures as cf
from common import ask, trace, sys_msg, vram_plan, gather, council_pool
from svod import svod

PROFILES = {"fast": (3, 1), "deep": (3, 5), "pro": (5, 7), "mega": (5, 12), "max": (5, 20)}
POOL = ["opus", "glm", "cascade", "coder", "body"]

def _ev(event, **kw):
    return "data: " + json.dumps({"event": event, **kw}, ensure_ascii=False) + "\n\n"

def proxy_engine(url, q, profile):
    req = urllib.request.Request(url, data=json.dumps({"q": q, "profile": profile}).encode(),
                                 headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
    with urllib.request.urlopen(req, timeout=3600) as r:
        for line in r:
            yield line.decode("utf-8", "replace")

def run(q, profile="fast", max_stages=None, scope=None):
    """Генератор SSE-строк. scope=(Coordinator, rid) — NX10-B12: отмена запроса останавливает этапы и не пускает опоздавшие ответы в свод."""
    cancelled = lambda: bool(scope) and scope[0].req[scope[1]]["state"] != "ACTIVE"
    eng = os.environ.get("NOX_COUNCIL_ENGINE")
    if eng:
        try:
            acc = []
            for ln in proxy_engine(eng, q, profile):
                acc.append(ln); yield ln
            trace("council", {"q": q, "profile": profile, "mode": "engine", "n": len(acc)}); return
        except Exception as e:
            yield _ev("warn", text=f"движок недоступен ({e}); встроенный режим")
    n_exp, n_st = PROFILES.get(profile, PROFILES["fast"])
    n_st = min(n_st, max_stages or n_st)
    pool = council_pool(POOL)   # + новые живые советники из model_map (topology.extra_advisors)
    experts = vram_plan(pool, cap=min(5, n_exp)) or pool[:n_exp]  # cap=min(5, VRAM); топология: down пропускаем
    yield _ev("start", profile=profile, experts=experts, stages=n_st)
    state = {"q": q}; prev = None; notes = ""
    for st in range(1, n_st + 1):
        if cancelled(): yield _ev("cancelled", stage=st, text="запрос отменён"); return
        prompt = q if not prev else f"{q}\n\nПредыдущий этап (улучши, найди дыры, не повторяй):\n{prev[:1500]}"
        msgs = [sys_msg(), {"role": "user", "content": prompt}]
        ex = cf.ThreadPoolExecutor(max_workers=len(experts))
        res, late = gather({ex.submit(ask, e, msgs, 600): e for e in experts})   # по готовности, медленные -> late
        ex.shutdown(wait=False, cancel_futures=True)
        if cancelled(): yield _ev("cancelled", stage=st, text="запрос отменён; результаты этапа отброшены"); return
        for w in late: yield _ev("late", stage=st, who=w, text="не успел к своду (ответ уйдёт в трассу)")
        for who, txt in res.items():
            yield _ev("opinion", stage=st, who=who, text=txt)
        if not res:
            yield _ev("hold", stage=st, text="HOLD: ни один эксперт не ответил"); break
        s = svod(q, res)
        yield _ev("stage", stage=st, text=s["final"], stages=s["stages"])
        # адаптивный стоп: если свод почти не изменился
        if prev and _same(prev, s["final"]) and st < n_st:
            yield _ev("stop", stage=st, text="адаптивный стоп: ответ стабилен"); prev = s["final"]; break
        prev = s["final"]
    yield _ev("final", text=prev, profile=profile)
    trace("council", {"q": q, "profile": profile, "mode": "builtin", "final": prev})

def _same(a, b):
    A, B = set(a.lower().split()), set(b.lower().split())
    return len(A & B) / max(1, len(A | B)) > 0.85
