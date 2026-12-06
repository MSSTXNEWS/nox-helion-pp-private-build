#!/usr/bin/env python3
"""Read-only six-channel NOX status monitor for the K1 server."""
from __future__ import annotations

import fcntl
import argparse
import json
import os
import signal
import stat
import shutil
import subprocess
import sys
import tempfile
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
SAFE_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
EXPECTED_HOST = os.environ.get("NOX_EXPECTED_HOST", "").strip()
EXPECTED_INSTANCE_ID = os.environ.get("NOX_EXPECTED_INSTANCE_ID", "").strip()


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


def path_has_symlink(path: Path) -> bool:
    current = Path(path.anchor)
    for part in path.parts[1:]:
        current = current / part
        try:
            if current.is_symlink():
                return True
        except OSError:
            return True
    return False


def command(args: list[str], timeout: int = COMMAND_TIMEOUT) -> dict:
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False,
                                env={"PATH": SAFE_PATH, "LANG": "C.UTF-8", "LC_ALL": "C"})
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
    executable = shutil.which("supervisorctl", path=SAFE_PATH)
    if not executable:
        return {"status": "UNAVAILABLE", "output": "supervisorctl not found on fixed system PATH"}
    return command([executable, "status"], timeout=COMMAND_TIMEOUT)


def channel_resources() -> dict:
    result = {"status": "OK", "cpu_count": os.cpu_count(), "load_average": None,
              "memory_total_bytes": None, "memory_available_bytes": None, "workspace_free_bytes": None,
              "cgroup_cpu_max": None, "cgroup_memory_max_bytes": None, "cgroup_memory_current_bytes": None}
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
        cpu_max = Path("/sys/fs/cgroup/cpu.max")
        if cpu_max.is_file():
            result["cgroup_cpu_max"] = cpu_max.read_text().strip()
        memory_max = Path("/sys/fs/cgroup/memory.max")
        memory_current = Path("/sys/fs/cgroup/memory.current")
        if memory_max.is_file():
            value = memory_max.read_text().strip()
            result["cgroup_memory_max_bytes"] = None if value == "max" else int(value)
        if memory_current.is_file():
            result["cgroup_memory_current_bytes"] = int(memory_current.read_text().strip())
    except (OSError, ValueError):
        result["status"] = "PARTIAL"
    try:
        import shutil
        result["workspace_free_bytes"] = shutil.disk_usage("/workspace").free
    except OSError:
        result["status"] = "PARTIAL"
    return result


def channel_gpu() -> dict:
    executable = shutil.which("nvidia-smi", path=SAFE_PATH)
    if not executable:
        return {"status": "UNAVAILABLE", "output": "nvidia-smi not found on fixed system PATH"}
    return command([executable, "--query-gpu=index,name,memory.total,memory.used,utilization.gpu,driver_version",
                    "--format=csv,noheader,nounits"], timeout=COMMAND_TIMEOUT)


def channel_legacy_poller() -> dict:
    executable = shutil.which("supervisorctl", path=SAFE_PATH)
    if not executable:
        return {"status": "UNAVAILABLE", "supervisor": {"status": "UNAVAILABLE"},
                "heartbeat": {"status": "UNKNOWN"}}
    service = command([executable, "status", "nox_control_poll"], timeout=COMMAND_TIMEOUT)
    is_running = (service.get("status") == "OK" and
                  any(line.startswith("nox_control_poll RUNNING") for line in service.get("output", "").splitlines()))
    try:
        heartbeat_stat = (STATE / "poller.hb").lstat()
        if not stat.S_ISREG(heartbeat_stat.st_mode):
            raise OSError("heartbeat is not a regular file")
        age_raw = time.time() - heartbeat_stat.st_mtime
        age = int(age_raw)
        heartbeat = {"mtime_utc": datetime.fromtimestamp(heartbeat_stat.st_mtime, timezone.utc).isoformat(),
                     "age_seconds": age, "size_bytes": heartbeat_stat.st_size,
                     "status": "OK" if -30 <= age_raw <= 90 else "STALE_OR_FUTURE"}
    except OSError:
        heartbeat = {"status": "MISSING"}
    status = "OK" if is_running and heartbeat.get("status") == "OK" else "DEGRADED"
    return {"status": status,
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
    parser = argparse.ArgumentParser(description="Read-only six-channel NOX monitor")
    parser.add_argument("--once", action="store_true", help="write one snapshot and exit")
    args = parser.parse_args()
    if path_has_symlink(Path("/workspace")) or path_has_symlink(ROOT) or not ROOT.is_dir():
        print("NOX_SIX_CHANNELS_HOLD workspace_missing_or_symlink", flush=True)
        return 78
    if (not EXPECTED_HOST or not EXPECTED_INSTANCE_ID or
            EXPECTED_HOST != f"c.{EXPECTED_INSTANCE_ID}" or
            os.uname().nodename != EXPECTED_HOST):
        print("NOX_SIX_CHANNELS_HOLD expected_host_mismatch", flush=True)
        return 78
    for path in (REPORTS, STATE):
        if path_has_symlink(path):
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
        lock_handle.close()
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
            if args.once:
                return 0 if summary == "OK" else 1
            time.sleep(max(1, INTERVAL - int(time.monotonic() - cycle_start)))
        return 0
    finally:
        lock_handle.close()


if __name__ == "__main__":
    sys.exit(main())

