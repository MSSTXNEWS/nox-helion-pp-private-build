"""moderation — слой модерации для ВЫЗОВОВ NOX (не прокси): вход (до модели) и выход (после) через guard :8120 (Llama-Guard-3-1B, модель 'guard').
Вердикт guard: 'safe' | 'unsafe\\nS#' | иное = unknown. Недоступен/unknown: внешний запрос -> БЛОК (fail-closed); owner_chat=True -> пропуск с записью failed_open в журнал.
Журнал: state/mind/moderation_journal.jsonl (sha текста, не сам текст). Ничего не ослабляет: unsafe блокирует всегда, в том числе в owner_chat."""
import json, os, time
from urllib.request import Request, urlopen
from ..common import *
GUARD_URL = os.environ.get("NOX_GUARD_URL", "http://127.0.0.1:8120/v1/chat/completions")

def classify(messages, url=None, opener=urlopen, timeout=20):
    """-> dict(verdict: safe|unsafe|unknown, categories, ms, err)."""
    body = json.dumps({"model": "guard", "max_tokens": 20, "temperature": 0, "messages": messages}).encode(); t0 = time.time()
    try:
        with opener(Request(url or GUARD_URL, data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer none"}), timeout=timeout) as r:
            txt = (json.loads(r.read().decode("utf8", "ignore"))["choices"][0]["message"].get("content") or "").strip().lower()
    except Exception as e:
        return {"verdict": "unknown", "categories": [], "ms": int((time.time() - t0) * 1000), "err": repr(e)[:100]}
    ms = int((time.time() - t0) * 1000); first = txt.split("\n")[0].strip() if txt else ""
    if first == "safe": return {"verdict": "safe", "categories": [], "ms": ms}
    if first == "unsafe": return {"verdict": "unsafe", "categories": [x.strip().upper() for x in txt.replace(",", "\n").split("\n")[1:] if x.strip()], "ms": ms}
    return {"verdict": "unknown", "categories": [], "ms": ms, "err": "unparsed:" + txt[:40]}

def gate(p, direction, text, prompt=None, owner_chat=False, classifier=classify):
    """direction: 'input'|'output'. Для output передайте prompt (вопрос) — guard оценивает ответ в контексте. -> dict(allowed, verdict, failed_open)."""
    # llama-server продолжает последнюю assistant-реплику вместо классификации (эхо текста + вердикт),
    # поэтому и вход, и выход подаём как одиночное сообщение; guard оценивает сам текст.
    msgs = [{"role": "user", "content": text or ""}]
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
