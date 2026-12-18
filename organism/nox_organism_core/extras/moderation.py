"""moderation — слой модерации для ВЫЗОВОВ NOX (не прокси): вход (до модели) и выход (после) через guard :8121 (Qwen3Guard-Gen-0.6B).
Вердикт guard: 'safe' | 'unsafe\\nS#' | иное = unknown. Недоступен/unknown: внешний запрос -> БЛОК (fail-closed); owner_chat=True -> пропуск с записью failed_open в журнал.
Журнал: state/mind/moderation_journal.jsonl (sha текста, не сам текст). Ничего не ослабляет: unsafe блокирует всегда, в том числе в owner_chat."""
import json, os, time
from urllib.request import Request, urlopen
from ..common import *
GUARD_URL = os.environ.get("NOX_GUARD_URL", "http://127.0.0.1:8121/classify")  # Qwen3Guard-Gen-0.6B (nox_guard_q3); Llama-Guard-3-1B давал ложные unsafe на русском

def classify(messages, url=None, opener=urlopen, timeout=20):
    """-> dict(verdict: safe|unsafe|unknown, categories, ms, err). messages: [user] (вход) или [user, assistant] (выход)."""
    body = json.dumps({"messages": messages}).encode(); t0 = time.time()
    try:
        with opener(Request(url or GUARD_URL, data=body, headers={"Content-Type": "application/json"}), timeout=timeout) as r:
            d = json.loads(r.read().decode("utf8", "ignore"))
    except Exception as e:
        return {"verdict": "unknown", "categories": [], "ms": int((time.time() - t0) * 1000), "err": repr(e)[:100]}
    ms = int((time.time() - t0) * 1000); v = str(d.get("verdict") or "").lower()
    if v in ("safe", "unsafe"): return {"verdict": v, "categories": d.get("categories") or [], "ms": ms}
    return {"verdict": "unknown", "categories": [], "ms": ms, "err": "unparsed:" + str(d)[:40]}

def gate(p, direction, text, prompt=None, owner_chat=False, classifier=classify):
    """direction: 'input'|'output'. Для output передайте prompt (вопрос) — guard оценивает ответ в контексте. -> dict(allowed, verdict, failed_open)."""
    # Qwen3Guard-Gen оценивает пару (вопрос, ответ) нативно; вход — одиночное user-сообщение.
    if direction == "output": msgs = [{"role": "user", "content": prompt or "Ответь."}, {"role": "assistant", "content": text or ""}]
    else: msgs = [{"role": "user", "content": text or ""}]
    c = classifier(msgs); v = c["verdict"]; failed_open = False
    if v == "safe": allowed = True
    elif v == "unsafe": allowed = False
    else: allowed = bool(owner_chat); failed_open = allowed
    rec = {"ts": iso(), "dir": direction, "verdict": v, "cats": c.get("categories"), "allowed": allowed, "failed_open": failed_open, "owner_chat": bool(owner_chat),
           "sha": sha256(text or "")[:12], "ms": c.get("ms"), "err": c.get("err")}
    try: jappend(os.path.join(p.state, "mind", "moderation_journal.jsonl"), rec)
    except Exception: pass
    return {"allowed": allowed, "verdict": v, "categories": c.get("categories"), "failed_open": failed_open}

def last_user_text(messages):
    for m in reversed(messages or []):
        if isinstance(m, dict) and m.get("role") == "user": return str(m.get("content") or "")
    return ""

def guarded(p, caller, model, system, user, owner_chat=False, classifier=classify, **kw):
    """Обёртка над любым caller(p, model, system, user, **kw) -> dict(ok,text,content,...). Блок -> ok=False, why=MODERATION_INPUT/OUTPUT."""
    gi = gate(p, "input", user, owner_chat=owner_chat, classifier=classifier)
    if not gi["allowed"]: return {"ok": False, "why": "MODERATION_INPUT", "verdict": gi["verdict"], "ms": 0}
    r = caller(p, model, system, user, **kw)
    if not r.get("ok"): return r
    go = gate(p, "output", r.get("content") or r.get("text") or "", prompt=user, owner_chat=owner_chat, classifier=classifier)
    if not go["allowed"]: return {"ok": False, "why": "MODERATION_OUTPUT", "verdict": go["verdict"], "ms": r.get("ms", 0)}
    return r
