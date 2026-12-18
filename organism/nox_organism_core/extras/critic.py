"""critic — устойчивая связка think->critic через :8200. Читает content И reasoning_content.
Вердикт: PASS | FIX | NO_VERDICT. Пустой/нечитаемый ответ = NO_VERDICT, никогда не PASS."""
import json, re, time, os
from urllib.request import Request, urlopen
from ..common import *

URL = os.environ.get("NOX_PROXY_URL", "http://127.0.0.1:8200/v1/chat/completions")
MIN_TOK = {"mind": 1800, "analyze": 1800, "think": 600, "reflex": 80}
TMO = {"analyze": (100, 100), "mind": (100, 100), "think": (45, 100), "reflex": (12, 12)}   # (min, max) c
_V = re.compile(r"(?im)^\W*(?:verdict|вердикт)?\W*\b(PASS|FIX)\b")
_VL = re.compile(r"(?i)(?:verdict|вердикт)\s*[:=]\s*(PASS|FIX)\b")

def extract(resp):
    """-> (content, reasoning_content) из ответа chat.completions; ошибки структуры -> ('','')."""
    try:
        m = resp["choices"][0]["message"]
        return (m.get("content") or "").strip(), (m.get("reasoning_content") or m.get("reasoning") or "").strip()
    except Exception:
        return "", ""

def verdict(content, reasoning):
    """PASS/FIX берём из content (начало строки) либо из явной строки 'VERDICT: X' в reasoning. Иначе NO_VERDICT."""
    for txt in (content,):
        m = _V.search(txt or "")
        if m: return m.group(1).upper(), "content"
    m = _VL.findall(content or "")
    if m: return m[-1].upper(), "content"
    m = _VL.findall(reasoning or "")
    if m: return m[-1].upper(), "reasoning"
    return "NO_VERDICT", None

def call(p, model, system, user, max_tokens=None, timeout=None, opener=urlopen, moderate=False, classifier=None):
    """Один вызов. STOP -> без запроса. max_tokens/timeout поднимаются до минимума роли. Результат: dict(ok,text,content,reasoning,ms,why)."""
    if stop_active(p): return {"ok": False, "why": "STOP", "ms": 0}
    if moderate:   # слой модерации: вход+выход через guard :8120, fail-closed
        from . import moderation as M
        return M.guarded(p, lambda *a, **k: call(*a, **k), model, system, user, classifier=classifier or M.classify, max_tokens=max_tokens, timeout=timeout, opener=opener)
    mt = max(int(max_tokens or 0), MIN_TOK.get(model, 200))
    lo, hi = TMO.get(model, (45, 100)); to = min(hi, max(lo, int(timeout or lo)))
    body = json.dumps({"model": model, "temperature": 0.2, "max_tokens": mt,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    t0 = time.time()
    try:
        with opener(Request(URL, data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer none"}), timeout=to) as r:
            resp = json.loads(r.read().decode("utf8", "ignore"))
    except Exception as e:
        return {"ok": False, "why": f"error:{type(e).__name__}:{str(e)[:80]}", "ms": int((time.time() - t0) * 1000), "max_tokens": mt, "timeout": to}
    c, rs = extract(resp); ms = int((time.time() - t0) * 1000)
    if not c and not rs: return {"ok": False, "why": "EMPTY", "ms": ms, "max_tokens": mt, "timeout": to}
    return {"ok": True, "content": c, "reasoning": rs, "text": c or rs, "had_content": bool(c), "ms": ms, "max_tokens": mt, "timeout": to}

def think_critic(p, goal, prefix="", caller=call, busy=lambda: False):
    """think -> analyze. critic_ok=True ТОЛЬКО если analyze вернул разбираемый PASS/FIX. reflex — отдельное поле, вердикт не подменяет."""
    t = caller(p, "think", (prefix + "\nКороткий план в 3 шага.").strip(), goal, moderate=True)
    if not t["ok"]: return {"stage": "think", "think": _brief(t), "verdict": "NO_VERDICT", "critic_ok": False, "ok": False}
    plan = t["text"][-700:]
    if busy(): return {"stage": "yielded", "ok": False, "think": _brief(t), "verdict": "NO_VERDICT", "critic_ok": None}   # чат/STOP появились: уступаем, пробу не засчитываем
    a = caller(p, "analyze", "Ты независимый критик. Найди конкретные изъяны плана. Первая строка ответа: PASS или FIX, затем одно предложение.", plan, moderate=True)
    if not a["ok"]: v, src = "NO_VERDICT", None
    else: v, src = verdict(a["content"], a["reasoning"])
    return {"stage": "analyze", "ok": True, "think": _brief(t), "critic": _brief(a), "verdict": v, "verdict_from": src,
            "critic_ok": v in ("PASS", "FIX"), "plan_preview": plan[:200]}

def _brief(r):
    return {k: r.get(k) for k in ("ok", "why", "ms", "had_content", "max_tokens", "timeout") if k in r} | ({"preview": (r.get("text") or "")[:160]} if r.get("ok") else {})
