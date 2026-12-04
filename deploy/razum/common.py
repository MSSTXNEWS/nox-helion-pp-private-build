# -*- coding: utf-8 -*-
"""NOX razum: общие утилиты. Только stdlib. Ничего не выдумывает: нет сервиса -> None/HOLD."""
import json, os, re, time, urllib.request, threading
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
TRACES = STATE + "/razum_traces"          # трассы для будущей дистилляции (обучение НЕ запускаем)
PORTS = {  # живые llama-серверы; переопределяются env NOX_PORT_<NAME>
    "body": 8104, "opus": 8192, "glm": 8191, "coder": 8193, "cascade": 8194,
}
HOST = os.environ.get("NOX_HOST", "127.0.0.1")
TOPO_FILE = os.environ.get("NOX_TOPOLOGY") or (STATE + "/nox_topology.json")
_topo = {"mtime": None, "data": {}}
def topology():
    """state/nox_topology.json (его пишет brain_boot.py). Нет файла/битый -> {} (тогда дефолты). Перечитывается по mtime."""
    try:
        mt = os.path.getmtime(TOPO_FILE)
        if _topo["mtime"] != mt:
            _topo["data"] = json.load(open(TOPO_FILE, encoding="utf-8")); _topo["mtime"] = mt
    except Exception:
        _topo["data"], _topo["mtime"] = {}, None
    return _topo["data"]
def _tentry(name):
    t = topology()
    if name == "body":
        b = t.get("body")
        return b if isinstance(b, dict) else ({"url": t["body_url"], "status": "up"} if t.get("body_url") else None)
    return (t.get("advisors") or {}).get(name)
def model_of(name):
    """Для моделей за swap: id модели, который надо передать в запросе (иначе None)."""
    e = _tentry(name)
    return (e or {}).get("model") if (e or {}).get("via") == "swap" else None
def url(name):
    """Адрес модели. Приоритет: env NOX_<NAME>_URL -> env NOX_PORT_<NAME> -> topology (status up; down -> None, честно) -> дефолт-порт.
    None = модели нет."""
    u = os.environ.get("NOX_" + name.upper() + "_URL")
    if u:
        return u.rstrip("/")
    if os.environ.get("NOX_PORT_" + name.upper()):
        return f"http://{HOST}:{port(name)}"
    e = _tentry(name)
    if e is not None:
        return e["url"].rstrip("/") if e.get("status") == "up" and e.get("url") else None
    p = port(name)
    return f"http://{HOST}:{p}" if p else None
def port(name):
    return int(os.environ.get("NOX_PORT_" + name.upper(), PORTS.get(name, 0)) or 0)

def by_role(role):
    """topology.by_role[role] (лучшая доступная модель роли из model_map) или None = роли нет (HOLD, не выдумываем)."""
    return (topology().get("by_role") or {}).get(role)

def council_pool(fixed, body="body"):
    """Пул советников: фиксированные (opus/glm/cascade/coder) + ВСЕ живые советники из topology (extra_advisors: новые крупные из model_map,
    крупные первыми) + тело последним. Дубликаты по (model,port) убираются; down отсекает vram_plan. env NOX_COUNCIL_POOL (через запятую) перекрывает."""
    e = os.environ.get("NOX_COUNCIL_POOL")
    if e: return [x.strip() for x in e.split(",") if x.strip()]
    t = topology(); adv = t.get("advisors") or {}
    base = [n for n in fixed if n != body]
    extra = [n for n in (t.get("extra_advisors") or []) if n in adv and n not in base and adv[n].get("status") == "up"]
    seen, out = set(), []
    for n in base + extra:
        a = adv.get(n) or {}
        key = (a.get("model"), a.get("port")) if a.get("status") == "up" else n
        if key in seen: continue
        seen.add(key); out.append(n)
    return out + ([body] if body in fixed else [])

def _gpu_total_gb():
    """Реальный объём VRAM первого GPU (nvidia-smi), ГБ; None если не определить. Кэш на процесс."""
    global _GPU_TOT
    try: return _GPU_TOT
    except NameError: pass
    t = None
    try:
        import subprocess
        o = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.split()
        if o: t = int(o[0]) / 1024.0
    except Exception: pass
    _GPU_TOT = t
    return t

def _vram_budget(budget_gb=None):
    """Бюджет VRAM для vram_plan: явный аргумент > NOX_VRAM_GB > автоопределение (nvidia-smi) > 48.
    ЗАЩИТА: значение больше реального объёма GPU (наследие лаунчеров NOX_VRAM_GB=200) обрезается до реального -> совет не раздувает план за пределы железа."""
    try: b = float(budget_gb or os.environ.get("NOX_VRAM_GB") or 0)
    except ValueError: b = 0.0
    tot = _gpu_total_gb()
    if b <= 0: b = tot or 48.0
    if tot and b > tot + 0.5: b = tot
    elif not tot and b > 96: b = 96.0       # GPU не определился: 200 ГБ заведомо нереально, потолок 96
    return b

def vram_plan(names, cap=5, budget_gb=None):
    """Какие советники можно звать разом: не больше cap и чтобы НЕрезидентные (swap, грузятся в VRAM) влезли в свободный VRAM.
    Резидентные уже в памяти -> бесплатны. Нет данных о размере -> считаем 20 ГБ для swap (крупные ~20ГБ на 48ГБ не ставим разом)."""
    budget = _vram_budget(budget_gb)
    ents = {n: (_tentry(n) or {}) for n in names}
    free = budget - sum(float(e.get("vram_gb") or 0) for e in ents.values() if e.get("kind") == "resident" and e.get("status") == "up")
    out, used = [], 0.0
    for n in names:
        if len(out) >= cap: break
        e = ents[n]
        if e.get("status") == "down": continue
        if e.get("kind") == "swap":
            need = float(e.get("vram_gb") or 20)
            if used + need > max(free, 0): continue
            used += need
        out.append(n)
    return out

def gather(futs, deadline=None, grace=None):
    """Собирает результаты по готовности (as_completed). futs: {future: name}. Ждёт не дольше deadline с; после первого ответа
    дожидается остальных не дольше grace с. Возвращает ({name: result}, [не успели]). Не успевшие НЕ блокируют: ответят позже -> trace late."""
    deadline = float(deadline or os.environ.get("NOX_ADVISOR_DEADLINE", 120))
    grace = float(grace if grace is not None else os.environ.get("NOX_SVOD_GRACE", 25))
    t0 = time.time(); got, first = {}, None
    import concurrent.futures as cf
    pending = set(futs)
    while pending:
        lim = deadline if first is None else min(deadline, (first - t0) + grace)
        left = lim - (time.time() - t0)
        if left <= 0: break
        done, pending = cf.wait(pending, timeout=left, return_when=cf.FIRST_COMPLETED)
        for f in done:
            try:
                r = f.result()
                if r:
                    got[futs[f]] = r
                    if first is None: first = time.time()
            except Exception: pass
    late = [futs[f] for f in pending]
    for f in pending:
        f.add_done_callback(lambda f, n=futs[f]: _late(n, f))
    return got, late
def _late(name, f):
    try:
        r = f.result()
        if r: trace("late_advisor", {"who": name, "text": r[:1500]})
    except Exception: pass

_lock = threading.Lock()
def trace(kind, rec):
    """Журнал jsonl: state/razum_traces/<kind>.jsonl (для ночного поглощения под гейтом TRAIN_OK)."""
    try:
        os.makedirs(TRACES, exist_ok=True)
        rec = dict(rec, ts=time.time())
        with _lock, open(f"{TRACES}/{kind}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception:
        pass

# NOX_BRINGUP_P3
import threading as _th
_TL = _th.local()
def last_logprobs():
    return getattr(_TL, "lp", None)

def ask(name_or_port, messages, max_tokens=512, temp=0.6, timeout=300):
    """OpenAI-совместимый запрос к llama-server. None если недоступен (честный HOLD)."""
    base = f"http://{HOST}:{name_or_port}" if isinstance(name_or_port, int) else url(name_or_port)
    if not base:
        return None
    mdl = None if isinstance(name_or_port, int) else model_of(name_or_port)
    def _try(no_think):
        payload = {"messages": messages, "max_tokens": max_tokens, "temperature": temp}
        if no_think: payload["chat_template_kwargs"] = {"enable_thinking": False}  # ответ сразу в content, быстрее
        if mdl: payload["model"] = mdl   # swap маршрутизирует по полю model
        if os.environ.get("NOX_KV_REUSE", "1") == "1": payload["cache_prompt"] = True   # ACCEL: переиспользование KV общего префикса (llama.cpp); выкл NOX_KV_REUSE=0
        if os.environ.get("NOX_LOGPROBS", "1") == "1": payload["logprobs"] = True
        req = urllib.request.Request(base + "/v1/chat/completions",
                                     data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            _c = json.load(r)["choices"][0]; m = _c["message"]
            try:
                _l = [x["logprob"] for x in ((_c.get("logprobs") or {}).get("content") or []) if "logprob" in x]
                _TL.lp = _l or None
            except Exception: _TL.lp = None
        txt = (m.get("content") or "").strip()
        if not txt:                                   # «думающие» модели кладут ответ в reasoning_content
            txt = (m.get("reasoning_content") or "").strip()
        return re.sub(r"(?is)<think>.*?</think>\s*", "", txt).strip() or None
    if os.environ.get("NOX_ASK_CLASSIFY", "1") == "0":     # старое поведение: ретрай без think на ЛЮБУЮ ошибку
        try:
            return _try(True)
        except Exception:
            try: return _try(False)
            except Exception: return None
    try:
        return _try(True)
    except Exception as e:
        # PERF-04: повтор без enable_thinking — только если параметр отвергнут (400/«unknown»/«unexpected»/enable_thinking).
        # 429/503/таймаут/сеть -> None (без шторма повторов).
        if not _think_rejected(e): return None
        try: return _try(False)
        except Exception: return None

def _think_rejected(e):
    """True, если ошибка говорит, что сервер не принял enable_thinking/chat_template_kwargs."""
    import urllib.error
    code = getattr(e, "code", None)
    if code in (429, 502, 503, 504): return False
    if not isinstance(e, urllib.error.HTTPError):
        return False                       # таймаут/сеть/разбор ответа — причина не в параметре
    try: body = e.read().decode("utf-8", "ignore").lower()
    except Exception: body = ""
    if code == 400: return True
    return any(w in body for w in ("enable_thinking", "chat_template", "unknown", "unexpected"))

# ── PERF-03: отмена запросов по id. Флаг в словаре; проверяется между токенами стрима и между стадиями каскада.
# ОГРАНИЧЕНИЕ: уже идущий блокирующий urlopen (не-стрим ask/senior_ask) принудительно не прервать — он дорабатывает,
# но новые вызовы моделей после отмены не стартуют. Стрим прерывается закрытием соединения (llama-server останавливает генерацию).
_cancel = {}
_cancel_lock = threading.Lock()
def cancel(rid):
    if not rid: return False
    with _cancel_lock:
        now = time.time()
        for k in [k for k, t in _cancel.items() if now - t > 900]: _cancel.pop(k, None)   # чистка старых флагов
        _cancel[str(rid)] = now
    return True
def is_cancelled(rid):
    return bool(rid) and str(rid) in _cancel
def cancel_clear(rid):
    with _cancel_lock: _cancel.pop(str(rid), None)

def ask_stream(name_or_port, messages, max_tokens=512, temp=0.6, timeout=300, rid=None):
    """PERF-02: потоковый запрос (SSE /v1/chat/completions stream:true). Генератор текстовых дельт.
    Любая ошибка -> молча ничего не отдаёт (вызывающий откатывается на ask). <think>-блоки вырезаются."""
    base = f"http://{HOST}:{name_or_port}" if isinstance(name_or_port, int) else url(name_or_port)
    if not base:
        return
    mdl = None if isinstance(name_or_port, int) else model_of(name_or_port)
    payload = {"messages": messages, "max_tokens": max_tokens, "temperature": temp, "stream": True,
               "chat_template_kwargs": {"enable_thinking": False}}
    if mdl: payload["model"] = mdl
    try:
        req = urllib.request.Request(base + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json", "Accept": "text/event-stream"})
        r = urllib.request.urlopen(req, timeout=timeout)
    except Exception:
        return
    pend, inthink, OPEN, CLOSE = "", False, "<think>", "</think>"
    try:
        with r:                                   # закрытие генератора закрывает сокет -> сервер прекращает генерацию
            for raw in r:
                if rid and is_cancelled(rid): return
                line = raw.decode("utf-8", "ignore").strip()
                if not line.startswith("data:"): continue
                data = line[5:].strip()
                if data == "[DONE]": break
                try: t = (json.loads(data)["choices"][0].get("delta") or {}).get("content") or ""
                except Exception: continue
                if not t: continue
                pend += t
                while True:                       # фильтр <think>…</think> (теги могут рваться между чанками)
                    if inthink:
                        i = pend.find(CLOSE)
                        if i < 0: pend = pend[-len(CLOSE):]; break
                        pend = pend[i + len(CLOSE):].lstrip(); inthink = False; continue
                    i = pend.find(OPEN)
                    if i >= 0:
                        if pend[:i]: yield pend[:i]
                        pend = pend[i + len(OPEN):]; inthink = True; continue
                    k = 0
                    for n in range(min(len(OPEN) - 1, len(pend)), 0, -1):
                        if OPEN.startswith(pend[-n:]): k = n; break
                    out, pend = pend[:len(pend) - k], pend[len(pend) - k:]
                    if out: yield out
                    break
            if pend and not inthink: yield pend
    except GeneratorExit:
        raise
    except Exception:
        return

VOICE = ("Ты — NOX. Отвечай ПО-РУССКИ, от первого лица, сразу финальным ответом, "
         "без служебного текста и без упоминания советников. Глубоко, по делу, без лести.")
def sys_msg(extra=""):
    try:                                   # NOX_STYLE_P1: манера ответа из answer_style.json (стабильный префикс; extra — в конце)
        import answer_style as _as
        return _as.sys_msg(VOICE, extra)
    except Exception:
        return {"role": "system", "content": VOICE + (" " + extra if extra else "")}

def touch_chat():
    """Метка «пользователь сейчас в чате»: саморабота (selfwork.py) уступает GPU, пока метка свежая."""
    try:
        os.makedirs(STATE, exist_ok=True)
        with open(STATE + "/chat_active.json", "w") as f: json.dump({"ts": time.time()}, f)
    except Exception: pass

# ── ВНЕШНИЕ СТАРШИЕ СОВЕТНИКИ (через штатный шлюз :8793, model=provider/model) ──
# Только для сложных/глубоких запросов. Лимит/занятость -> None (молча), локальная база всё равно отвечает.
def _load_persist_env():
    """ПЕРСИСТ: конфиг старших/каскада с диска переживает любой рестарт мозга (гварды/manager_loop).
    env из launcher-а имеет приоритет (setdefault), файл заполняет пропуски."""
    try:
        d = json.load(open(STATE + "/nox_env.json", encoding="utf-8"))
        for k, v in (d or {}).items():
            if v is not None: os.environ.setdefault(k, str(v))
    except Exception:
        pass
_load_persist_env()
def _seniors_map():
    """alias -> 'provider/model'. Пишется активатором из ALIAS_PM роутера (с учётом блок-листа/лимитов)."""
    try:
        return json.load(open(STATE + "/seniors_map.json", encoding="utf-8"))
    except Exception:
        return {}
GW8793 = os.environ.get("NOX_ADVISORS_GW", "http://127.0.0.1:8793/v1/chat/completions")
SENIORS = [s.strip() for s in os.environ.get("NOX_SENIORS", "").split(",") if s.strip()]
if not SENIORS:                      # нет env -> берём из сохранённой карты (первые 3), чтобы старшие жили сами
    try: SENIORS = list(_seniors_map())[:3]
    except Exception: SENIORS = []
# ПОСТОЯННЫЙ СОВЕТ через рабочий шлюз :8793 (локальные провайдеры, напр. llm7: gemma3/mistral-nemo/codestral) — замена сломанного swap.
COUNCIL = [s.strip() for s in os.environ.get("NOX_COUNCIL_LOCAL", "").split(",") if s.strip()]
def senior_ask(alias, messages, max_tokens=700, temp=0.6, timeout=None):
    pm = _seniors_map().get(alias)
    if not pm:
        return None
    timeout = timeout or float(os.environ.get("NOX_SENIOR_DEADLINE", "12"))
    payload = {"model": pm, "messages": messages, "max_tokens": max_tokens, "temperature": temp}
    try:
        req = urllib.request.Request(GW8793, data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            m = json.load(r)["choices"][0]["message"]
        txt = (m.get("content") or "").strip() or (m.get("reasoning_content") or "").strip()
        return re.sub(r"(?is)<think>.*?</think>\s*", "", txt).strip() or None
    except Exception:
        return None   # лимит выжат / занят / ошибка -> пропускаем, база отвечает
