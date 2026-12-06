#!/usr/bin/env python3
# NOX v12: observational manager, NOT an additional queue, lease owner or autodeployer.
# Repair: the historical version overwrote state/nox_work.json with file inventory.
# Never delete weights/caches, download models, alter STOP, restart services,
# create TaskIDs, fake COMBANK receipts or overwrite incumbent queue data.
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

SCHEMA = "nox.manager-inventory.v12"
GI = 1024 ** 3
MAX_BYTES = 16 * 1024 * 1024
MAX_LINE = 128 * 1024
_ID = re.compile(r"^[A-Za-z0-9._:/-]{1,160}$")


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def regular_json(path, default=None):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            s = os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_size > MAX_BYTES:
                raise ValueError("untrusted JSON file")
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("oversized JSON")
        return json.loads(raw)
    except FileNotFoundError:
        return default


def source_count(root):
    """Bounded read of the incumbent selfwork queue. Never creates a queue."""
    state = root / "state"
    table = regular_json(state / "nox_work.json", {})
    if not isinstance(table, dict):
        raise ValueError("unknown existing queue schema")
    rows = table.get("zadachi_open")
    if rows is None:
        rows = table.get("open", [])
    if type(rows) is not list:
        raise ValueError("unknown existing queue rows")
    ids = set()
    for x in rows[:50000]:
        if isinstance(x, str):
            tid = "sha:" + hashlib.sha256(x.encode("utf-8")).hexdigest()[:20]
        elif isinstance(x, dict):
            tid = x.get("id")
            if not tid:
                desc = x.get("desc") or x.get("описание") or x.get("title") or x.get("task")
                tid = "sha:" + hashlib.sha256(desc.encode("utf-8")).hexdigest()[:20] if isinstance(desc, str) else None
        else:
            tid = None
        if isinstance(tid, str) and len(tid) <= 160:
            ids.add(tid)
    jsonl = state / "selfwork/queue.jsonl"
    unreadable = 0
    try:
        fd = os.open(jsonl, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as f:
            s = os.fstat(f.fileno())
            if not stat.S_ISREG(s.st_mode) or s.st_size > MAX_BYTES:
                raise ValueError("oversized queue")
            for line in f:
                if len(line) > MAX_LINE:
                    unreadable += 1
                    continue
                try:
                    row = json.loads(line)
                    tid = row.get("id") if isinstance(row, dict) else None
                    if isinstance(tid, str) and len(tid) <= 160:
                        ids.add(tid)
                except (ValueError,TypeError):
                    unreadable += 1
    except FileNotFoundError:
        pass
    done = regular_json(state / "selfwork/done.json", {})
    if not isinstance(done, dict):
        raise ValueError("untrusted selfwork status")
    return {
        "source_task_ids_observed": len(ids),
        "unknown_or_bad_lines": unreadable,
        "queue_sources": [str(state / "nox_work.json"), str(jsonl)],
        "selfwork_staged_or_done": len(set(done) & ids),
        "authoritative_combank_accepted": "NOT_MEASURED",
        "source_file_preserved": True,
    }


def resources(root):
    fs = os.statvfs(root)
    result = {
        "disk_free_gib": round(fs.f_bavail * fs.f_frsize / GI, 2),
        "disk_free_percent": round(100 * fs.f_bavail / max(1, fs.f_blocks), 2),
    }
    try:
        cg = Path("/sys/fs/cgroup")
        mx = (cg / "memory.max").read_text().strip()
        cur = (cg / "memory.current").read_text().strip()
        if mx.isdigit() and cur.isdigit():
            result["ram_headroom_percent"] = round(
                max(0, (int(mx) - int(cur)) * 100 / max(1, int(mx))), 2
            )
    except (OSError,ValueError):
        pass
    try:
        p = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total,memory.free,utilization.gpu",
             "--format=csv,noheader,nounits"],
            text=True, capture_output=True, timeout=4, check=False,
        )
        if p.returncode == 0:
            rows = []
            for line in p.stdout.splitlines()[:8]:
                try:
                    t, f, u = (float(x.strip()) for x in line.split(","))
                    if t > 0 and 0 <= f <= t and 0 <= u <= 100:
                        rows.append({"vram_free_percent": round(100*f/t, 2),
                                     "gpu_util_percent": u})
                except (ValueError, TypeError):
                    continue
            result["gpus"] = rows
    except (OSError, subprocess.TimeoutExpired):
        pass
    return result


def availability():
    """Only a readiness probe, not model initialization or GPU reset."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open("http://127.0.0.1:8200/v1/models", timeout=3) as reply:
            body = reply.read(32769)
            if len(body) > 32768:
                return {"state": "HOLD_OVERSIZED"}
            data = json.loads(body)
            models = data.get("data") if isinstance(data, dict) else None
            return {"state": "OBSERVED", "model_entries": len(models) if isinstance(models, list) else None}
    except (OSError, ValueError, urllib.error.HTTPError):
        return {"state": "UNREACHABLE"}


def model_map(root):
    p = root / "ops/nox_manager/model_map.json"
    try:
        raw = regular_json(p, None)
        if raw is None:
            return {"state": "NOT_FOUND"}
        if not isinstance(raw, list):
            return {"state": "UNKNOWN_SCHEMA"}
        listed = sum(isinstance(m, dict) for m in raw)
        missing = 0
        for row in raw[:1000]:
            if isinstance(row, dict) and row.get("class") == "disk":
                path = row.get("path")
                if isinstance(path, str) and path.startswith(str(root) + "/") and not Path(path).exists():
                    missing += 1
        return {"state": "READ_ONLY", "entries": listed, "missing_paths_observed": missing}
    except (OSError,ValueError):
        return {"state": "UNREADABLE"}


def inspect(root):
    root = Path(root)
    if not root.is_dir() or root.is_symlink() or not (root/"state").is_dir():
        raise ValueError("NOX_ROOT_UNVERIFIED")
    r = {"schema": SCHEMA, "observed_at_utc": utc(),
         "only_one_incumbent_queue": True,
         "queue_mutations": 0, "models_downloaded": 0,
         "cache_files_deleted": 0, "services_restarted": 0,
         "native_15_running": "UNVERIFIED",
         "accepted_task_ids": "UNVERIFIED"}
    r["resources"] = resources(root)
    try:
        r["queue"] = source_count(root)
    except (OSError,ValueError,TypeError):
        r["queue"] = {"state": "HOLD_QUEUE_UNAVAILABLE"}
    r["model_catalog"] = model_map(root)
    r["model_server"] = availability()
    reasons = []
    m = r["resources"]
    if m["disk_free_gib"] < 15 or m["disk_free_percent"] < 10:
        reasons.append("DISK_PRESSURE_REQUIRES_VERIFIED_RECLAIM")
    if m.get("ram_headroom_percent", -1) < 15:
        reasons.append("CGROUP_RAM_RESERVE_LOW_OR_UNOBSERVED")
    if "gpus" not in m:
        reasons.append("GPU_UNKNOWN")
    elif any(g["vram_free_percent"] < 10 for g in m["gpus"]):
        reasons.append("VRAM_RESERVE_LOW")
    if r["queue"].get("state") == "HOLD_QUEUE_UNAVAILABLE":
        reasons.append("CANON_QUEUE_READ_FAILED")
    if r["model_server"]["state"] != "OBSERVED":
        reasons.append("MODEL_SERVER_UNAVAILABLE")
    r["holds"] = reasons
    r["proposed_repairs"] = [
        {"code": "SOURCE_PRIORITY_FIX", "status": "APPLIED_IN_TRACKED_SOURCE",
         "detail": "Old manager must not overwrite state/nox_work.json"},
        {"code": "RESOURCE_CLEANUP", "status": "REQUIRES_PROVENANCE_AND_OWNER_CAS",
         "detail": "No wildcard delete of models, HF cache or checkpoints"},
        {"code": "REAL_OWNER_BINDING", "status": "NOT_PROVEN",
         "detail": "Connect owner TaskPacket/CAS/STOP to native inference callsite"},
    ]
    return r


def write_json_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".nox-manager-v12-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, sort_keys=True, allow_nan=False)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def run(root):
    report = inspect(root)
    state = Path(root) / "state"
    write_json_atomic(state/"manager_inventory_v12.json", report)
    with (state/"manager_loop.log").open("a", encoding="utf-8") as f:
        f.write(report["observed_at_utc"] + " | v12: diagnostic_only; queue_preserved; "
                + ",".join(report["holds"])[:250] + "\n")
    return report


def selftest():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as td:
        root = Path(td)
        (root/"state/selfwork").mkdir(parents=True)
        source = root/"state/nox_work.json"
        source.write_text(json.dumps({"open": [{"id":"EXISTING-1","desc":"a task"}]}))
        prior = source.read_bytes()
        snap = source_count(root)
        assert snap["source_task_ids_observed"] == 1
        result = run(root)
        assert result["queue_mutations"] == 0
        assert source.read_bytes() == prior
        assert (root/"state/manager_inventory_v12.json").is_file()
        assert result["accepted_task_ids"] == "UNVERIFIED"
    return {"offline_selftest": "PASS", "native_K1": "NOT_RUN",
            "production_15": "NOT_ATTESTED"}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=os.environ.get("NOX_ROOT", "/workspace/nox"))
    p.add_argument("--selftest", action="store_true")
    args = p.parse_args()
    print(json.dumps(selftest() if args.selftest else run(args.root),
                     ensure_ascii=False, sort_keys=True))
