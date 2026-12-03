# -*- coding: utf-8 -*-
"""#11 SMART-ЧАТ: рефлекс -> память -> ТЕЛО (черновик) -> СОВЕТ (параллельно советники) -> СВОД -> ФИНАЛ голосом NOX.
Глубина по роутеру (HOLD нет готовой модели -> эвристика в коде). Тело недоступно -> честная ошибка, не выдумка."""
import os
import sqlite3
import threading
import supercontext
import concurrent.futures as cf
from common import ask, sys_msg, trace, vram_plan, gather, topology
from reflex import reflex
import router as _router
from memory import Memory
from svod import svod
from ostatok import calibrate, VoiceKeeper

ADVISORS = ["opus", "glm", "qwq", "coder", "cascade"]  # крупный консилиум; llama-swap свопает их по очереди (веса в RAM), зовём всех
MAX_PAR = 5
_connections = threading.local()
def mem():
    if not hasattr(_connections, "memory"):
        _connections.memory = Memory()
    return _connections.memory

def depth(q):
    """Эвристический роутер глубины (HOLD: микро-классификатор). 0 быстро / 1 совет / 2 глубоко."""
    n = len(q); hard = any(w in q.lower() for w in ("докажи", "спроектируй", "архитектур", "почему", "сравни", "план", "стратег", "юридическ", "код"))
    return 2 if (n > 400 or (hard and n > 80)) else 1 if (n > 60 or hard) else 0

def chat(q, source="owner", force_depth=None, memory=True):
    if memory and source == "owner":
        from night_chat import command
        studio_result = command(q)
        if studio_result is not None:
            return studio_result
    rf = reflex(q, source)
    if rf["action"] in ("block", "answer"):
        return {"final": rf["reply"], "path": "reflex:" + rf["why"], "stages": {}}
    owner_turn = memory and source == "owner"
    signals = {}
    if owner_turn:
        try:
            from micro_signals import observe_text
            signals = observe_text(q)
        except (ImportError, OSError, ValueError):
            signals = {"status": "unavailable"}
    view = supercontext.consult(q, signals) if owner_turn else {}
    # With the holder available, the body receives a grounded brief and the cited material.
    # Without it, preserve the previous local memory route for the owner's conversation.
    ctx = mem().context(q) if owner_turn and view.get("status") != "ready" else {"core": [], "recall": []}
    extra = ""
    if ctx["core"]: extra += " Ядро: " + " ".join(ctx["core"])[:600]
    if ctx["recall"]: extra += " Помню: " + " ; ".join(r["text"][:200] for r in ctx["recall"])
    msgs = [sys_msg(extra)]
    if view.get("status") == "ready":
        extra += " " + supercontext.STANCES[view["stance"]]
        msgs[0] = sys_msg(extra)
        # Keep the model's interpretation and the owner's words separate.
        material = {"пометка":"Рабочее предположение держателя, проверь по источникам.",
                    "подсказка":view["focus"], "источники":view.get("evidence", []),
                    "полнота":view["complete"], "локальная_проверка":view.get("check")}
        if view.get("choice"):
            material["творческий_выбор"] = view["choice"]
        msgs.append({"role":"user", "content":supercontext.packed(material)})
    msgs.append({"role":"user","content":q})
    rt = None
    if force_depth is None:
        try: rt = _router.route(q)          # Arch-Router, если роль router доступна; иначе None -> эвристика
        except Exception: rt = None
    d = force_depth if force_depth is not None else (rt["depth"] if rt else depth(q))
    if force_depth is None and view.get("route") == "council":
        d = max(1, d)
    body = ask("body", msgs, max_tokens=700 if d == 0 else 900)
    if body is None:
        return {"final": None, "path": "HOLD:body-down", "stages": {}, "holder": supercontext.receipt(view)}
    if d == 0:
        out = {"final": VoiceKeeper().clean(body), "path": "body", "stages": {}}
    else:
        cands = {"body": body}
        want = 2 if d == 1 else MAX_PAR   # 2 Глубоко / 3 Совет -> весь совет
        who = vram_plan(ADVISORS, cap=want)          # cap=min(5, влезает по VRAM); down в topology пропускаются
        ex = cf.ThreadPoolExecutor(max_workers=max(1, len(who)))
        fs = {ex.submit(ask, a, msgs, 700, 0.6, float(os.environ.get("NOX_ADVISOR_DEADLINE", 120)) + 30): a for a in who}
        got, late = gather(fs, record_text=False)                        # свод по готовности: не ждём самого медленного
        ex.shutdown(wait=False, cancel_futures=True)
        cands.update(got)
        if len(cands) == 1:
            out = {"final": VoiceKeeper().clean(body), "path": "body(no-advisors)", "stages": {}}
        else:
            s = svod(q, cands, persona=extra, record_text=False)
            out = {"final": VoiceKeeper().clean(s["final"]), "path": f"smart:d{d}", "router": (rt or {}).get("by", "heuristic"), "stages": s["stages"], "ranking": s["ranking"],
                   "advisors": {"asked": who, "answered": list(got), "late": late}}
    out["confidence"] = calibrate(out["final"] or "")
    if owner_turn and out["final"]:
        try:
            ep = supercontext.remember(q, out["final"], view)
        except (OSError, ValueError, sqlite3.Error):
            ep = None
        out["holder"] = supercontext.receipt(view)
        out["holder"]["episode"] = ep
        if signals:
            out["holder"]["signals"] = signals
        mem().add(0, f"Q: {q[:300]}", src=source); mem().add(1, f"A: {out['final'][:400]}", src="nox")
    trace("chat", {"path": out["path"], "owner_memory": bool(owner_turn), "conf": out["confidence"]})
    return out
