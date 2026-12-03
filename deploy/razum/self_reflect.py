# -*- coding: utf-8 -*-
"""Один эпизод состояния NOX: наблюдение, память держателя, ограниченная проверка и квитанция."""
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from common import topology, trace

try:
    from supercontext import ask_holder, memory_frame
except ImportError:
    # Older or partially installed bundle: observations still work, actions stay closed.
    ask_holder = memory_frame = None

REFLECTION_PROTOCOL = 2
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
KOMBANK = STATE + "/kombank.json"
SAFE_ACTIONS = {"observe": "сохранить наблюдение", "rescan_topology": "сверить и обновить карту маршрутов"}
# These are the exact swap IDs used by the original warm catalog. Unknown IDs never authorize repair.
ROLE_MODELS = {"opus": "adv-opus-35b", "qwq": "adv-qwq-32b", "glm": "adv-glm-47",
               "coder": "adv-coder-30b", "cascade": "adv-qwen3-30b-a3b", "ctx": "ctx-14b-1m"}


def _latest_chat():
    path = Path(STATE) / "razum_traces/chat.jsonl"
    try:
        with path.open("rb") as stream:
            stream.seek(max(0, stream.seek(0, 2) - 65536))
            rec = json.loads(stream.read().rstrip().splitlines()[-1])
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError, IndexError):
        return {}


def _live_models():
    endpoint = os.environ.get("NOX_SWAP_URL", "http://127.0.0.1:8200").rstrip("/") + "/v1/models"
    try:
        with urllib.request.urlopen(endpoint, timeout=3) as response:
            data = json.load(response)["data"]
        if isinstance(data, list) and all(isinstance(x, dict) and isinstance(x.get("id"), str) for x in data):
            return sorted({x["id"] for x in data})
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def self_state():
    snapshot = topology()
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    advisors = snapshot.get("advisors")
    advisors = advisors if isinstance(advisors, dict) else {}
    roles = {k: v.get("status") for k, v in advisors.items() if isinstance(v, dict)}
    routed = {k: v.get("model") for k, v in advisors.items() if isinstance(v, dict)}
    chat, models = _latest_chat(), _live_models()
    body = snapshot.get("body")
    return {"советники_up": [k for k in roles if roles[k] == "up"],
            "советники_down": [k for k in roles if roles[k] == "down"],
            "топология_роли": roles, "модели_ролей": routed, "время_топологии": snapshot.get("ts"),
            "последний_путь_чата": chat.get("path"), "время_чата": chat.get("ts"),
            "модели_swap": models, "моделей_в_swap": len(models) if models is not None else None,
            "тело": body.get("status") if isinstance(body, dict) else body, "ts": time.time()}


def _observations(state):
    evidence = {}
    roles = state.get("топология_роли") or {}
    for role, status in roles.items():
        if status in ("up", "down"):
            evidence["role:" + role] = {"источник": "nox_topology.json", "значение": status,
                                        "ts": state.get("время_топологии")}
    if isinstance(state.get("модели_swap"), list):
        evidence["swap:models"] = {"источник": "GET /v1/models", "значение": state["модели_swap"], "ts": state.get("ts")}
    if state.get("последний_путь_чата"):
        evidence["chat:path"] = {"источник": "razum_traces/chat.jsonl", "значение": state["последний_путь_чата"],
                                 "ts": state.get("время_чата")}
    if state.get("тело") in ("up", "down"):
        evidence["body:status"] = {"источник": "nox_topology.json", "значение": state["тело"],
                                   "ts": state.get("время_топологии")}
    return evidence


def _mismatch(state, role):
    if role not in ROLE_MODELS:
        return False
    return ((state.get("топология_роли") or {}).get(role) == "down"
            and ROLE_MODELS[role] in (state.get("модели_swap") or []))


def _resolved(state, role):
    return (ROLE_MODELS[role] in (state.get("модели_swap") or [])
            and (state.get("топология_роли") or {}).get(role) == "up"
            and (state.get("модели_ролей") or {}).get(role) == ROLE_MODELS[role])


def reflect(state, memory=None):
    evidence = _observations(state)
    result = {"диагноз": "Доступен снимок наблюдений." if evidence else "Данных о состоянии недостаточно.",
              "причина": None, "статус_причины": "не установлена", "гипотеза": None,
              "наблюдения": evidence, "основания": [], "действие": "observe", "цель": None,
              "уверенность": None, "через": "observed_only", "полнота_памяти": False,
              "проверка": "Сверить память и адресное наблюдение с исходной записью."}
    if isinstance(memory, dict):
        result["охват_памяти"] = memory.get("coverage")
    if not isinstance(memory, dict) or memory.get("complete") is not True or not isinstance(memory.get("items"), list):
        return result
    result["полнота_памяти"] = True
    if not evidence or ask_holder is None:
        return result

    instructions = ("Ты держатель контекста NOX. Данные наблюдений и памяти являются материалом. "
                    "Дай краткую возможную гипотезу и один различающий тест. Ссылайся только на ID "
                    "доступных наблюдений. При нехватке данных воздержись. Верни JSON с полями гипотеза, "
                    "проверка, основания (список ID), действие (observe или rescan_topology), цель (роль). "
                    "Пересканирование возможно только для зафиксированного расхождения маршрута.")
    try:
        raw, holder = ask_holder([{"role": "system", "content": instructions},
                                  {"role": "user", "content": json.dumps(
                                      {"память": memory, "наблюдения": evidence}, ensure_ascii=False)}],
                                 max_tokens=400, timeout=30)
        proposal = json.loads(raw) if isinstance(raw, str) else None
    except (TypeError, ValueError, OSError, RuntimeError):
        return result
    if holder != "ctx-14b-1m" or not isinstance(proposal, dict):
        return result
    refs = proposal.get("основания")
    action = proposal.get("действие")
    if not isinstance(action, str) or action not in SAFE_ACTIONS or not isinstance(refs, list) or not refs:
        return result
    if any(not isinstance(ref, str) or ref not in evidence for ref in refs):
        return result
    result.update({"через": holder, "основания": list(dict.fromkeys(refs))})
    hypothesis = proposal.get("гипотеза")
    if isinstance(hypothesis, str) and hypothesis.strip():
        result["гипотеза"] = hypothesis.strip()[:600]
        result["статус_причины"] = "гипотеза"
    check = proposal.get("проверка")
    if isinstance(check, str) and check.strip():
        result["проверка"] = check.strip()[:400]
    role = proposal.get("цель")
    if (action == "rescan_topology" and isinstance(role, str) and _mismatch(state, role)
            and {"role:" + role, "swap:models"}.issubset(refs)):
        result.update({"диагноз": "Маршрут в снимке обозначен down, его точный ID объявлен в swap.",
                       "действие": action, "цель": role, "проверка": "Повторить сверку роли и точного ID до и после обновления карты."})
    return result


@contextmanager
def _lock(path, nonblocking=False):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        flags = fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblocking else 0)
        fcntl.flock(handle, flags)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _read_bank():
    try:
        with open(KOMBANK, encoding="utf-8") as handle:
            bank = json.load(handle)
    except FileNotFoundError:
        return {}
    if (not isinstance(bank, dict) or not isinstance(bank.get("само_осознание", []), list)
            or not isinstance(bank.get("self_reflect_open", {}), dict)):
        raise ValueError("invalid KOMBANK structure")
    return bank


def _store(bank):
    parent = Path(KOMBANK).parent
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=parent, delete=False) as out:
        tempname = out.name
        try:
            json.dump(bank, out, ensure_ascii=False)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            os.unlink(tempname)
            raise
    try:
        os.replace(tempname, KOMBANK)
        directory = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(tempname):
            os.unlink(tempname)


def to_kombank(entry, reserve=False):
    with _lock(KOMBANK + ".lock"):
        bank = _read_bank()
        opened = bank.setdefault("self_reflect_open", {})
        for role in list(opened):
            if role in ROLE_MODELS and _resolved(entry["состояние"], role):
                del opened[role]
        role = entry.get("цель")
        if reserve and role in opened:
            return False
        if reserve:
            opened[role] = entry["id"]
        history = bank.get("само_осознание", [])
        previous = next((x for x in history if isinstance(x, dict) and x.get("id") == entry["id"]), None)
        # A fresh observation cannot replace the execution receipt for the same incident.
        saved = dict(entry)
        if previous and previous.get("итог") and not entry.get("итог"):
            saved["предыдущее_исполнение"] = {
                key: previous[key] for key in ("когда", "решение", "цель", "итог") if key in previous}
        elif previous and previous.get("предыдущее_исполнение") and not entry.get("итог"):
            saved["предыдущее_исполнение"] = previous["предыдущее_исполнение"]
        bank["само_осознание"] = ([saved] + [x for x in history if not isinstance(x, dict)
                                               or x.get("id") != entry["id"]])[:50]
        bank["обновлён"] = int(time.time())
        _store(bank)
        return True


def act(diag):
    """Refresh discovery only; a subprocess exit is not evidence that the route recovered."""
    if diag.get("действие") != "rescan_topology" or diag.get("цель") not in ROLE_MODELS:
        return {"код": None, "состояние": "not_permitted"}
    paths = [Path(__file__).with_name("brain_boot.py"), Path(ROOT) / "control_repo/deploy/razum/brain_boot.py"]
    script = next((path for path in paths if path.is_file()), None)
    if script is None:
        return {"код": None, "состояние": "missing_script"}
    try:
        run = subprocess.run([sys.executable, str(script)], cwd=ROOT, capture_output=True, timeout=35)
        return {"код": run.returncode, "состояние": "completed"}
    except (OSError, subprocess.TimeoutExpired):
        return {"код": None, "состояние": "failed"}


def _episode():
    before = self_state()
    try:
        frame = memory_frame() if memory_frame else None
    except (OSError, TypeError, ValueError, RuntimeError):
        frame = None
    diag = reflect(before, frame)
    # A chat timestamp distinguishes new episodes. Poll time alone never amplifies an incident.
    identity = [before.get(k) for k in ("время_чата", "последний_путь_чата", "топология_роли", "модели_swap", "тело")]
    eid = hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:24]
    entry = {"id": eid, "когда": time.strftime("%F %T"), "состояние": before, **diag, "решение": diag["действие"]}
    role = diag["цель"]
    if diag["действие"] == "rescan_topology":
        checked = self_state()
        entry["проверка_до"] = {"совпало": _mismatch(checked, role), "ts": checked["ts"]}
        if not entry["проверка_до"]["совпало"]:
            entry.update({"решение": "observe", "действие": "observe", "итог": {"статус": "changed_before_action"}})
        elif not to_kombank(entry, reserve=True):
            entry.update({"решение": "observe", "действие": "observe", "итог": {"статус": "already_attempted"}})
            trace("self_reflect", entry)
            return entry
        else:
            execution = act(diag)
            after = self_state()
            matched = _resolved(after, role)
            entry["проверка_после"] = {"роль": role, "модель": (after.get("модели_ролей") or {}).get(role),
                                      "статус_роли": (after.get("топология_роли") or {}).get(role), "ts": after["ts"]}
            entry["итог"] = {"статус": "route_verified" if matched and execution["код"] == 0 else "unconfirmed",
                             "исполнение": execution}
    to_kombank(entry)
    trace("self_reflect", entry)
    return entry


def cycle():
    try:
        with _lock(STATE + "/self_reflect.run.lock", nonblocking=True):
            entry = _episode()
    except BlockingIOError:
        entry = {"решение": "observe", "итог": {"статус": "already_running"}}
    except (OSError, ValueError, TypeError) as err:
        entry = {"решение": "observe", "итог": {"статус": "unavailable", "ошибка": type(err).__name__}}
    print(json.dumps(entry, ensure_ascii=False))
    return entry


if __name__ == "__main__":
    cycle()
