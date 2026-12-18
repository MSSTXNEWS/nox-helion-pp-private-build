"""NOX role router: тонкий адаптер к LiteLLM :8200 (алиасы mind/think/analyze/reflex/translate).
Правила маршрутизации — только код, без промптов-ролей. Fallback-цепочки задаёт proxy/config.yaml (router_settings.fallbacks);
здесь дополнительно: если :8200 недоступен — прямой вызов :8104 (BODY)."""
import json, re, urllib.request, urllib.error, os

PROXY = os.environ.get("NOX_PROXY", "http://127.0.0.1:8200/v1/chat/completions")
DIRECT_BODY = "http://127.0.0.1:8104/v1/chat/completions"
ALIASES = ("mind", "think", "analyze", "reflex", "translate")

_TR = re.compile(r"(?i)^\s*(переведи|перевести|перевод\b|translate\b)|\bна\s+(английск|русск|китайск|немецк|французск|испанск)\w*\s*(язык)?\s*[:\n]")
_CODE = re.compile(r"(?i)```|traceback|\bdef \w+\(|\bclass \w+|\bSELECT\b.+\bFROM\b|регулярн|regex|скрипт|функци[юяи]|баг|ошибк\w+ в коде|stack ?trace|\bjson\b|\bsql\b|таблиц|датасет|проанализируй|анализ\b|статистик")
_THINK = re.compile(r"(?i)почему|докажи|обоснуй|пошагово|рассуд|рассужд|спланируй|план\b|сравни|стратег|вывед|реши задач|оптимальн|плюсы и минусы|что лучше")
_SIMPLE = re.compile(r"(?i)^\s*(привет|здравствуй|добр\w+ (утро|день|вечер)|спасибо|ок|окей|хорошо|понял|да|нет|пока|hi|hello|thanks)\W*$")

def _last_user(messages):
    for m in reversed(messages):
        if m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, list):
                c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
            return str(c or "")
    return ""

def route(messages):
    """-> (alias, reason). Детерминированно, без вызова моделей."""
    t = _last_user(messages)
    n = len(t)
    if _TR.search(t): return "translate", "translate_marker"
    if _CODE.search(t): return "analyze", "code_or_data_marker"
    if n > 1500 or _THINK.search(t): return "think", "complex_or_long"
    if _SIMPLE.match(t) or (n <= 40 and "?" not in t and "\n" not in t and len(messages) <= 2): return "reflex", "short_simple"
    return "mind", "default_dialog"

def chat(messages, alias=None, max_tokens=500, temperature=0.7, timeout=120, **extra):
    """Возвращает dict {text, alias, reason, via}. Бросает исключение только если недоступны и :8200, и :8104."""
    reason = "forced"
    if alias is None: alias, reason = route(messages)
    if alias not in ALIASES: raise ValueError("unknown alias %r" % alias)
    body = {"model": alias, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}; body.update(extra)
    def _post(url, b):
        rq = urllib.request.Request(url, data=json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(rq, timeout=timeout) as r: return json.loads(r.read())
    try:
        d = _post(PROXY, body); via = "proxy:8200"
    except (urllib.error.URLError, OSError, ValueError):
        b2 = dict(body, model="x"); d = _post(DIRECT_BODY, b2); via = "direct:8104"
    tx = (d["choices"][0]["message"].get("content") or "")
    tx = re.sub(r"(?s)<think>.*?</think>", "", tx).strip()
    return {"text": tx, "alias": alias, "reason": reason, "via": via}

if __name__ == "__main__":   # офлайн-самопроверка правил, без обращения к моделям
    cases = [("Привет", "reflex"), ("Переведи на английский: добрый день", "translate"), ("Напиши функцию на python ```def```", "analyze"),
             ("Почему небо голубое и как это связано с рассеянием?", "think"), ("Расскажи, как прошёл твой день и что ты думаешь о музыке", "mind")]
    bad = [(q, e, route([{"role": "user", "content": q}])[0]) for q, e in cases if route([{"role": "user", "content": q}])[0] != e]
    print("ROUTER_SELFTEST", "OK" if not bad else bad)
