# -*- coding: utf-8 -*-
"""NOX studii: общие утилиты. Только stdlib. Нет движка/сервиса -> честный HOLD (None/dict hold), ничего не выдумываем."""
import json, os, time, shutil, threading, urllib.request
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
TRACES = STATE + "/studii_traces"      # журналы/трассы для будущей дистилляции (обучение НЕ запускаем)
PORTS = {"body": 8104, "opus": 8192, "glm": 8191, "coder": 8193, "cascade": 8194,
         "whisper": 8300, "comfy": 8188}   # переопределяются env NOX_PORT_<NAME>
def port(name):
    return int(os.environ.get("NOX_PORT_" + name.upper(), PORTS.get(name, 0)) or 0)
_lock = threading.Lock()
def trace(kind, rec):
    try:
        os.makedirs(TRACES, exist_ok=True)
        with _lock, open(f"{TRACES}/{kind}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(rec, ts=time.time()), ensure_ascii=False) + "\n")
    except Exception:
        pass
def hold(reason, **kw):
    return dict(status="HOLD", reason=reason, **kw)
def have(cmd):
    return shutil.which(cmd) is not None
def train_ok():
    return os.path.exists(STATE + "/TRAIN_OK")
def ask(name_or_port, messages, max_tokens=700, temp=0.6, timeout=300):
    """OpenAI-совместимый llama-server. None если недоступен."""
    p = name_or_port if isinstance(name_or_port, int) else port(name_or_port)
    if not p:
        return None
    body = json.dumps({"messages": messages, "max_tokens": max_tokens, "temperature": temp}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{p}/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return (json.load(r)["choices"][0]["message"].get("content") or "").strip() or None
    except Exception:
        return None
VOICE = "Ты — NOX. Отвечай по-русски, от первого лица, по делу, без лести и служебного текста."
def sys_msg(extra=""):
    return {"role": "system", "content": VOICE + (" " + extra if extra else "")}
