# -*- coding: utf-8 -*-
"""NOX razum: общие утилиты. Только stdlib. Ничего не выдумывает: нет сервиса -> None/HOLD."""
import json, os, time, urllib.request, threading
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
TRACES = STATE + "/razum_traces"          # трассы для будущей дистилляции (обучение НЕ запускаем)
PORTS = {  # живые llama-серверы; переопределяются env NOX_PORT_<NAME>
    "body": 8104, "opus": 8192, "glm": 8191, "coder": 8193, "cascade": 8194,
}
HOST = os.environ.get("NOX_HOST", "127.0.0.1")
def url(name):
    """Адрес модели: env NOX_<NAME>_URL (полный base, напр. http://h:8104) -> иначе NOX_HOST:NOX_PORT_<NAME>/дефолт. None = модели нет."""
    u = os.environ.get("NOX_" + name.upper() + "_URL")
    if u:
        return u.rstrip("/")
    p = port(name)
    return f"http://{HOST}:{p}" if p else None
def port(name):
    return int(os.environ.get("NOX_PORT_" + name.upper(), PORTS.get(name, 0)) or 0)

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
    body = json.dumps({"messages": messages, "max_tokens": max_tokens, "temperature": temp}).encode()
    req = urllib.request.Request(base + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            m = json.load(r)["choices"][0]["message"]
        return (m.get("content") or "").strip() or None
    except Exception:
        return None

VOICE = ("Ты — NOX. Отвечай ПО-РУССКИ, от первого лица, сразу финальным ответом, "
         "без служебного текста и без упоминания советников. Глубоко, по делу, без лести.")
def sys_msg(extra=""):
    return {"role": "system", "content": VOICE + (" " + extra if extra else "")}
