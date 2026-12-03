# NOX resource manager. Supervisor calls one tick every 600 seconds.
import glob
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request


R = os.environ.get("NOX_ROOT", "/workspace/nox")
OPS = R + "/ops/nox_manager"
SWAP_URL = "http://127.0.0.1:8200"
REFLECTION_COOLDOWN = 3600
CHAT_SIGNAL_TTL = 1200


def sh(c):
    return subprocess.run(["bash", "-lc", c], capture_output=True, text=True).stdout.strip()


def free():
    return shutil.disk_usage("/workspace").free / 1e9


def read_swap_models():
    """A count is telemetry. Even a small valid profile does not imply a failure."""
    try:
        with urllib.request.urlopen(SWAP_URL + "/v1/models", timeout=8) as response:
            data = json.load(response)["data"]
        if isinstance(data, list) and all(isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"] for row in data):
            return {row["id"] for row in data}
    except (OSError, ValueError, KeyError, TypeError, urllib.error.URLError):
        pass
    return None


def topology_swap_models(state_dir):
    try:
        with (state_dir / "nox_topology.json").open(encoding="utf-8") as handle:
            swap = json.load(handle)["swap"]
        aliases = swap["models"]
        # Hostnames are normalized only for the known same local endpoint.
        if swap.get("url", "").rstrip("/") not in {SWAP_URL, "http://localhost:8200"} or swap.get("status") != "up":
            return None
        if isinstance(aliases, list) and all(isinstance(alias, str) and alias for alias in aliases):
            return set(aliases)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def recent_council_failure(state_dir, now):
    """Read only the last complete trace row. Never forward its question or answer."""
    try:
        with (state_dir / "razum_traces" / "chat.jsonl").open("rb") as handle:
            size = handle.seek(0, os.SEEK_END)
            start = max(size - 65536, 0)
            handle.seek(start)
            tail = handle.read(65536)
        if not tail.endswith(b"\n"):
            return False
        if start:
            tail = tail.partition(b"\n")[2]
        record = json.loads(tail.splitlines()[-1])
        age = now - float(record["ts"])
        return math.isfinite(age) and 0 <= age <= CHAT_SIGNAL_TTL and record.get("path") == "body(no-advisors)"
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return False


def claim_reflection(state_dir, incident, now):
    """Persist the intent before action. Keep unresolved incidents across process restarts."""
    ledger = state_dir / "manager_reflection.sqlite3"
    if incident is None and not ledger.exists():
        return False
    with sqlite3.connect(ledger, timeout=1) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS last_reflection (id INTEGER PRIMARY KEY, incident TEXT, dispatched REAL NOT NULL)")
        prev = db.execute("SELECT incident, dispatched FROM last_reflection WHERE id=1").fetchone()
        if incident is None:
            if prev and prev[0] is not None:
                db.execute("UPDATE last_reflection SET incident=NULL WHERE id=1")
            return False
        if prev and (prev[0] == incident or now < prev[1] + REFLECTION_COOLDOWN):
            return False
        db.execute("INSERT OR REPLACE INTO last_reflection VALUES (1,?,?)", (incident, now))
        return True


def call_reflection(root):
    # Only invoke the version that gates real effects. A partial rollout keeps observing.
    locations = (Path(__file__).resolve().parent / "razum", root / "control_repo/deploy/razum",
                 root / "razum", root / "deploy/razum")
    directory = next((p for p in locations if (p / "self_reflect.py").is_file()), None)
    if directory is None:
        return "reflection:HOLD-module"
    entry = ("import self_reflect as r, sys\n"
             "if getattr(r, 'REFLECTION_PROTOCOL', None) != 2: sys.exit(75)\n"
             "r.cycle()")
    try:
        completed = subprocess.run([sys.executable, "-c", entry], cwd=directory,
                                   env={**os.environ, "NOX_ROOT": str(root)},
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    except subprocess.TimeoutExpired:
        return "reflection:HOLD-timeout"
    if completed.returncode == 75:
        return "reflection:HOLD-version"
    return "reflection:cycle-returned" if completed.returncode == 0 else "reflection:HOLD-error"


def reflection_tick(root, now=None, probe=None, invoke=None):
    """Passive heartbeat; calls the existing one-shot cycle only for a concrete incident."""
    now = time.time() if now is None else now
    root = Path(root)
    state = root / "state"
    live = (probe or read_swap_models)()
    seen = topology_swap_models(state)
    count = "Н/Д" if live is None else str(len(live))
    info = "каскад:" + count
    mismatch = seen is not None and live is not None and seen != live
    fallback = recent_council_failure(state, now)
    if mismatch:
        delta = [sorted(live - seen), sorted(seen - live)]
        incident = "routes:" + hashlib.sha256(json.dumps(delta, ensure_ascii=False).encode()).hexdigest()
    elif fallback:
        incident = "chat:body(no-advisors)"
    elif live is None or seen is None:
        return info + "; reflection:telemetry-unknown"
    else:
        incident = None
    try:
        dispatch = claim_reflection(state, incident, now)
    except (sqlite3.Error, OSError):
        return info + "; reflection:HOLD-ledger"
    if not dispatch:
        return info + ("; reflection:healthy" if incident is None else "; reflection:held")
    result = (invoke or call_reflection)(root)
    if result in {"reflection:HOLD-module", "reflection:HOLD-version"}:
        # The cycle never started. A completed rollout may retry after the persisted cooldown.
        try:
            with sqlite3.connect(state / "manager_reflection.sqlite3", timeout=1) as db:
                db.execute("UPDATE last_reflection SET incident=NULL WHERE id=1 AND incident=? AND dispatched=?",
                           (incident, now))
        except sqlite3.Error:
            pass
    return info + "; " + result


def night_studio_tick(root):
    root = Path(root)
    if not (root / "state/night_studio.sqlite3").is_file():
        return "night-studio:disabled"
    locations = (Path(__file__).resolve().parent / "razum", root / "control_repo/deploy/razum",
                 root / "razum", root / "deploy/razum")
    directory = next((p for p in locations if (p / "night_cycle.py").is_file()), None)
    if directory is None:
        return "night-studio:unavailable"
    sys.path.insert(0,str(directory))
    try:
        from night_cycle import dispatch
        return "night-studio:" + dispatch(root=root)["status"]
    except (ImportError, OSError, sqlite3.Error, ValueError):
        return "night-studio:unavailable"
    finally:
        sys.path.pop(0)


def main():
    os.chdir(R)
    log=[]
    # The nightly collector owns only content-addressed disposable copies. Low
    # space does not authorize recursive deletion of project files or shared caches.
    remaining = free()
    if remaining < 10:
        log.append("мало_диска:%.1fГБ" % remaining)
    # 2 докачка карты в 10 потоков: если есть недостающее disk-модели и место
    try:
        mp=json.load(open(OPS+"/model_map.json"))
        miss=[e for e in mp if e.get("class")=="disk" and e.get("repo") and not(glob.glob(e["path"]+"/*.gguf") or glob.glob(e["path"]+"/*.safetensors") or glob.glob(e["path"]+"/*.bin"))]
        DA=R+"/control_repo/deploy/download_all.sh"
        if miss and os.path.exists(DA) and not sh("pgrep -f download_all"):  # предпочитаем download_all (RAM+диск, манифест)
            sh("nohup setsid timeout 6h bash %s >> %s/logs/download_all.log 2>&1 < /dev/null &"%(DA,R)); log.append("download_all:%d недост."%len(miss))
        elif miss and free()>6 and not sh("pgrep -f nox_manager/dl_daemon.py"):
            sh("cp %s/model_map.json %s/state/model_map.json; HF_HUB_ENABLE_HF_TRANSFER=1 nohup %s/venv/bin/python %s/dl_daemon.py >%s/agent/out/dl_daemon.log 2>&1 &"%(OPS,R,R,OPS,R))
            log.append("докачка:%d недост."%len(miss))
        elif not miss: log.append("карта полна")
    except Exception as e: log.append("карта_err:"+str(e)[:50])
    # Passive observation and bounded dispatch; this manager never restarts the model service.
    log.append(reflection_tick(R))
    log.append(night_studio_tick(R))
    # 4 осознание: код и задачи нокс
    try:
        work={"ts":int(time.time()),"kod":[],"done":[],"open":[]}
        for pat in ["agent/self_build/**/*.py","ops/claude/**/*.py","ops/dispatch_brain/*.py","runners/*.py"]:
            for fp in glob.glob(R+"/"+pat,recursive=True)[:300]: work["kod"].append(fp.replace(R+"/",""))
        for pat in ["state/*plan*.json*","state/*task*.json*"]:
            for fp in glob.glob(R+"/"+pat,recursive=True)[:300]:
                (work["done"] if "done" in fp.lower() else work["open"]).append(fp.replace(R+"/",""))
        for k in work:
            if isinstance(work[k],list): work[k]=sorted(set(work[k]))
        json.dump(work,open(R+"/state/nox_work.json","w"),ensure_ascii=False)
        log.append("осозн:код%d/done%d/open%d"%(len(work["kod"]),len(work["done"]),len(work["open"])))
    except Exception as e: log.append("осозн_err:"+str(e)[:50])
    open(R+"/state/manager_loop.log","a").write(time.strftime("%F %T ")+" | ".join(log)+"\n")
    print(time.strftime("%T"),"|".join(log),flush=True)


if __name__ == "__main__":
    main()
