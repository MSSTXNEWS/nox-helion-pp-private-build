#!/usr/bin/env python3
"""Read-only six-channel NOX status monitor for the K1 server."""
from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/workspace/nox")
REPORTS = ROOT / "control_reports"
STATE = ROOT / "state"
OUT_JSON = REPORTS / "nox_six_channels.json"
OUT_STATUS = REPORTS / "nox_six_channels.txt"
LOCK = STATE / "nox_six_channels.lock"
INTERVAL = 30
COMMAND_TIMEOUT = 10
STOP = False


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise RuntimeError(f"refusing symlink output: {path}")
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".tmp.", dir=str(path.parent))
    tmp = Path(temp_name)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(tmp, 0o640)
    os.replace(tmp, path)


def command(args: list[str], timeout: int = COMMAND_TIMEOUT) -> dict:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        output = (result.stdout + result.stderr).strip()
        return {"status": "OK" if result.returncode == 0 else "ERROR",
                "exit_code": result.returncode, "output": output[-12000:]}
    except FileNotFoundError:
        return {"status": "UNAVAILABLE", "output": f"command not installed: {args[0]}"}
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "output": f"command exceeded {timeout}s"}
    except OSError as exc:
        return {"status": "ERROR", "output": type(exc).__name__}


def channel_server() -> dict:
    try:
        uptime = Path("/proc/uptime").read_text().split()[0]
        return {"status": "OK", "host": os.uname().nodename, "utc": utc(),
                "uptime_seconds": int(float(uptime)), "root": str(ROOT)}
    except (OSError, ValueError, IndexError) as exc:
        return {"status": "ERROR", "error": type(exc).__name__}


def channel_services() -> dict:
    return command(["supervisorctl", "status"], timeout=COMMAND_TIMEOUT)


def channel_resources() -> dict:
    result = {"status": "OK", "cpu_count": os.cpu_count(), "load_average": None,
              "memory_total_bytes": None, "memory_available_bytes": None, "workspace_free_bytes": None}
    try:
        result["load_average"] = list(os.getloadavg())
    except (AttributeError, OSError):
        pass
    try:
        values = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            fields = line.split()
            if fields and fields[0] in ("MemTotal:", "MemAvailable:"):
                values[fields[0][:-1]] = int(fields[1]) * 1024
        result["memory_total_bytes"] = values.get("MemTotal")
        result["memory_available_bytes"] = values.get("MemAvailable")
    except (OSError, ValueError, IndexError):
        result["status"] = "PARTIAL"
    try:
        import shutil
        result["workspace_free_bytes"] = shutil.disk_usage("/workspace").free
    except OSError:
        result["status"] = "PARTIAL"
    return result


def channel_gpu() -> dict:
    return command(["nvidia-smi", "--query-gpu=index,name,memory.total,memory.used,utilization.gpu,driver_version",
                    "--format=csv,noheader,nounits"], timeout=COMMAND_TIMEOUT)


def channel_legacy_poller() -> dict:
    service = command(["supervisorctl", "status", "nox_control_poll"], timeout=COMMAND_TIMEOUT)
    try:
        stat = (STATE / "poller.hb").stat()
        heartbeat = {"mtime_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                     "age_seconds": max(0, int(time.time() - stat.st_mtime)), "size_bytes": stat.st_size}
    except OSError:
        heartbeat = {"status": "MISSING"}
    return {"status": "OK" if service["status"] == "OK" else service["status"],
            "supervisor": service, "heartbeat": heartbeat}


def channel_reports() -> dict:
    items = []
    try:
        for path in REPORTS.glob("*.txt"):
            if path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
            items.append({"name": path.name, "size_bytes": stat.st_size,
                          "mtime_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()})
    except OSError as exc:
        return {"status": "ERROR", "error": type(exc).__name__}
    items.sort(key=lambda item: item["mtime_utc"], reverse=True)
    return {"status": "OK", "count": len(items), "latest": items[:20]}


CHANNELS = {
    "channel1_server": channel_server,
    "channel2_services": channel_services,
    "channel3_resources": channel_resources,
    "channel4_gpu": channel_gpu,
    "channel5_control_poller": channel_legacy_poller,
    "channel6_recent_reports": channel_reports,
}


def one_channel(name: str, fn) -> tuple[str, dict]:
    started = time.monotonic()
    try:
        value = fn()
        value.setdefault("status", "OK")
    except Exception as exc:
        value = {"status": "ERROR", "error": type(exc).__name__}
    value["checked_utc"] = utc()
    value["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    return name, value


def snapshot() -> dict:
    results = {}
    with ThreadPoolExecutor(max_workers=6, thread_name_prefix="nox-status") as pool:
        futures = [pool.submit(one_channel, name, fn) for name, fn in CHANNELS.items()]
        for future in as_completed(futures):
            name, value = future.result()
            results[name] = value
    return {"schema": "NOX_SIX_CHANNEL_STATUS_V1", "generated_utc": utc(),
            "server": str(ROOT), "channels": {name: results[name] for name in CHANNELS}}


def signal_stop(signum, frame) -> None:
    global STOP
    STOP = True


def main() -> int:
    global STOP
    if ROOT.is_symlink() or not ROOT.is_dir():
        print("NOX_SIX_CHANNELS_HOLD workspace_missing_or_symlink", flush=True)
        return 78
    for path in (REPORTS, STATE):
        if path.is_symlink():
            print(f"NOX_SIX_CHANNELS_HOLD symlink_directory={path}", flush=True)
            return 78
        path.mkdir(parents=True, exist_ok=True)
    lock_flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    lock_fd = os.open(LOCK, lock_flags, 0o600)
    lock_handle = os.fdopen(lock_fd, "a+")
    try:
        fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("NOX_SIX_CHANNELS_HOLD another instance holds lock", flush=True)
        return 0
    signal.signal(signal.SIGTERM, signal_stop)
    signal.signal(signal.SIGINT, signal_stop)
    try:
        while not STOP:
            cycle_start = time.monotonic()
            result = snapshot()
            statuses = [value.get("status", "ERROR") for value in result["channels"].values()]
            summary = "OK" if all(status == "OK" for status in statuses) else "PARTIAL"
            result["overall_status"] = summary
            atomic_write(OUT_JSON, json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
            lines = [f"updated_utc={result['generated_utc']}", f"overall_status={summary}"]
            lines.extend(f"{name}={result['channels'][name].get('status', 'ERROR')}" for name in CHANNELS)
            atomic_write(OUT_STATUS, "\n".join(lines) + "\n")
            print(f"NOX_SIX_CHANNELS {summary} " + " ".join(lines[2:]), flush=True)
            if "--once" in sys.argv:
                return 0 if summary == "OK" else 1
            time.sleep(max(1, INTERVAL - int(time.monotonic() - cycle_start)))
        return 0
    finally:
        lock_handle.close()


if __name__ == "__main__":
    sys.exit(main())

