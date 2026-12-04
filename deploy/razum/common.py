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

def vram_plan(names, cap=5, budget_gb=None):
    """Какие советники можно звать разом: не больше cap и чтобы НЕрезидентные (swap, грузятся в VRAM) влезли в свободный VRAM.
    Резидентные уже в памяти -> бесплатны. Нет данных о размере -> считаем 20 ГБ для swap (крупные ~20ГБ на 48ГБ не ставим разом)."""
    budget = float(budget_gb or os.environ.get("NOX_VRAM_GB", 48))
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
        req = urllib.request.Request(base + "/v1/chat/completions",
                                     data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            m = json.load(r)["choices"][0]["message"]
        txt = (m.get("content") or "").strip()
        if not txt:                                   # «думающие» модели кладут ответ в reasoning_content
            txt = (m.get("reasoning_content") or "").strip()
        return re.sub(r"(?is)<think>.*?</think>\s*", "", txt).strip() or None
    try:
        return _try(True)
    except Exception:
        try: return _try(False)       # модель не приняла enable_thinking — повторяем без него
        except Exception: return None

VOICE = ("Ты — NOX. Отвечай ПО-РУССКИ, от первого лица, сразу финальным ответом, "
         "без служебного текста и без упоминания советников. Глубоко, по делу, без лести.")
def sys_msg(extra=""):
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
