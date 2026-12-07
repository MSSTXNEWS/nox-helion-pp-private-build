#!/usr/bin/env python3
"""NOX SuperCode v12.8: source-pinned, single-pass K1 activation request.

This script is an auditable orchestrator, NOT a new brain, queue, S03 store,
GPU owner, or acceptance authority. It reuses existing native components.
Source available on GitHub != confirmed physical K1 deployment.
"""
from __future__ import annotations
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path("/workspace/nox")
REPO = ROOT / "control_repo"
DEPLOY = REPO / "deploy"
STATE = ROOT / "state"
REPORTS = ROOT / "control_reports"
OUTPUT = REPORTS / "NOX_SUPERCODE_V12_8_K1.json"
LOCK = STATE / "nox_supercode_v12_8.lock"
SCHEMA = "nox.supercode.rollout.v12.8"
STOP = ("STOP", "STOP_ALL", "stop.active", "stop_global",
        "NOX_STOP", "owner_stop.active")
SOURCES = {
    "deploy/nox_passport_runtime_v12_7.py": "4c25fa09a690806edda3da42c82610199f00fbc2",
    "deploy/nox_metacognition_v12.py": "9e3dac90faced175843796863d0bbc0834680410",
    "deploy/nox_micro_runtime_policy_v12_6.json": "ddfe7dd4f531f62ce68170efccd0706923fe0a8a",
    "deploy/model_map.json": "f45b6bed31d3008762f4539ae68acc06b62f465f",
    "deploy/nox_k1_megafast_census_v12.py": "64f8a4af0849477a215b064edaca4dd02d936253",
    "deploy/nox_auto15_physical_observers_v12.py": "40430e886f096cef3d4c4af79bc96950df121fad",
    "deploy/nox_self_governance_v12_7.py": "b1ebcc80d1912b57a51d4998024558a3734d5fd8",
    "deploy/nox_p1_first_native_v12_6_1.py": "a9d32c523f555f11e8590cc56408cff6a3dfd2f1",
}
MODEL = {
    "id": "MCAND-001", "role": "MIC-028",
    "repo": "LiquidAI/LFM3-1.7B-GGUF",
    "revision": "main",
    "filename": "LFM3-1.7B-QAD-Q4_0.gguf",
    "sha256": "43a7d09a0e9cba91b63eb7052488b9564569bddfd65754d2e426465e572a7452",
    "license": "lfm1.0", "max_bytes": 1_300_000_000,
    "uri": "https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/resolve/main/LFM3-1.7B-QAD-Q4_0.gguf",
}
class Hold(Exception):
    pass

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def atomic(path, obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_REPORT_DESTINATION_UNTRUSTED")
    fd, temp = tempfile.mkstemp(prefix=".nox-v128-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
            f.write("\n"); f.flush(); os.fsync(f.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def check_stop():
    active = [p for name in STOP if (p := STATE / name).exists()]
    if active:
        raise Hold("HOLD_STOP_MARKER_ACTIVE")

def command(args, seconds=100):
    proc = None
    try:
        proc = subprocess.Popen(args, cwd=str(ROOT), start_new_session=True,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True,
                                encoding="utf-8", errors="replace")
        output, _ = proc.communicate(timeout=seconds)
        return {"rc": proc.returncode, "last_output": output[-1200:],
                "timed_out": False}
    except subprocess.TimeoutExpired:
        if proc:
            try: os.killpg(proc.pid, signal.SIGKILL)
            except OSError: pass
            try: proc.communicate(timeout=8)
            except Exception: pass
        return {"rc": 124, "last_output": "TIMEOUT", "timed_out": True}
    except OSError as e:
        return {"rc": 125, "last_output": type(e).__name__, "timed_out": False}

def git_blob(path):
    tracked = command(["git", "-C", str(REPO), "rev-parse",
                       "--verify", "HEAD:" + path], 12)
    work = command(["git", "-C", str(REPO), "hash-object",
                    "--no-filters", str(REPO / path)], 12)
    if tracked["rc"] or work["rc"]:
        raise Hold("HOLD_SOURCE_REVISION_UNAVAILABLE")
    return tracked["last_output"].strip(), work["last_output"].strip()

def preflight():
    if ROOT.resolve() != Path("/workspace/nox") or not (REPO / ".git").is_dir():
        raise Hold("HOLD_NOT_K1_CHECKOUT")
    if not STATE.is_dir() or not REPORTS.is_dir():
        raise Hold("HOLD_K1_STATE_OR_REPORT_DIRECTORY")
    check_stop()
    for path, digest in SOURCES.items():
        fp = REPO / path
        if not fp.is_file() or fp.is_symlink():
            raise Hold("HOLD_SOURCE_MISSING_" + path.replace("/", "_"))
        tracked, work = git_blob(path)
        if tracked != digest or work != digest:
            raise Hold("HOLD_SOURCE_DRIFT_" + path.replace("/", "_"))
    reg = DEPLOY / "nox_supercode_v12_contract.json"
    if reg.is_symlink() or not reg.is_file():
        raise Hold("HOLD_REGISTRY_MISSING")
    with reg.open("rb") as f:
        data = json.load(f)
    if (data.get("schema") != "nox.supercode.registry.v12.4" or
            data.get("counts", {}).get("PAS", 0) < 28 or
            any(not any(e.get("id") == "PAS-%04d" % n
                        for e in data.get("entries", []))
                for n in range(21, 29))):
        raise Hold("HOLD_V128_IDENTITIES_MISSING")
    return len(data["entries"])

def metrics():
    v = os.statvfs(str(ROOT))
    free = v.f_bavail * v.f_frsize / (1024**3)
    pct = 100.0 * v.f_bavail / max(1, v.f_blocks)
    ram = None
    try:
        cgroup = Path("/sys/fs/cgroup")
        maxraw = (cgroup / "memory.max").read_text().strip()
        used = int((cgroup / "memory.current").read_text().strip())
        if maxraw.isdigit():
            ram = max(0, int(maxraw) - used) / (1024**3)
    except (OSError, ValueError):
        pass
    return {"disk_free_gib": round(free, 2),
            "disk_free_pct": round(pct, 2),
            "cgroup_ram_free_gib": round(ram, 2) if ram is not None else None}

def role_census():
    with (DEPLOY / "nox_micro_runtime_policy_v12_6.json").open() as f:
        roles = json.load(f)["roles"]
    with (DEPLOY / "model_map.json").open() as f:
        models = json.load(f)
    names = {m["name"] for m in models}
    if len(roles) != 28 or len(set(r["id"] for r in roles)) != 28 or len(models) != 91:
        raise Hold("HOLD_MICRO_ROLE_OR_MODEL_MAP_DRIFT")
    return {"total": len(roles),
            "deterministic": sum(not r.get("model_names") for r in roles),
            "candidate_only": [r["id"] for r in roles
                               if r["residency"] == "CANDIDATE_NOT_IN_LIVE_MAP"],
            "unresolved_model_names":
                {r["id"]: [n for n in r["model_names"] if n not in names]
                 for r in roles if any(n not in names for n in r["model_names"])},
            "live_model_loads_proven": 0,
            "model_candidates_not_e2e_accepted": True}

def sha_file(path, max_bytes):
    h = hashlib.sha256(); size = 0
    with path.open("rb") as f:
        while True:
            block = f.read(1024 * 1024)
            if not block: break
            size += len(block)
            if size > max_bytes: raise Hold("HOLD_MODEL_OVERSIZED")
            h.update(block)
    return h.hexdigest(), size

def stage_model():
    """Download only the exact, immutable-content candidate, NOT activate it."""
    check_stop()
    m = metrics()
    if (m["disk_free_gib"] < 20 or m["disk_free_pct"] < 10 or
            m["cgroup_ram_free_gib"] is None or m["cgroup_ram_free_gib"] < 18):
        return {"state": "HOLD_RESOURCE_GATE", "resource": m}
    base = ROOT / "models"
    if not base.is_dir() or base.is_symlink():
        return {"state": "HOLD_MODEL_ROOT_UNKNOWN"}
    candidates = base / "candidates"
    if candidates.is_symlink(): return {"state": "HOLD_CANDIDATE_SYMLINK"}
    candidates.mkdir(mode=0o700, exist_ok=True)
    targetdir = candidates / "lfm3-1.7b-qad-q4"
    if targetdir.is_symlink(): return {"state": "HOLD_TARGET_SYMLINK"}
    targetdir.mkdir(mode=0o700, exist_ok=True)
    target = targetdir / MODEL["filename"]
    if target.is_symlink(): return {"state": "HOLD_WEIGHT_SYMLINK"}
    if target.exists():
        digest, n = sha_file(target, MODEL["max_bytes"])
        return {"state": "STAGED_SHA_MATCH_NOT_LOADED" if digest == MODEL["sha256"]
                else "HOLD_EXISTING_WEIGHT_SHA_MISMATCH", "bytes": n,
                "sha256_match": digest == MODEL["sha256"]}
    temp = targetdir / (MODEL["filename"] + ".v128.partial")
    if temp.exists(): return {"state": "HOLD_PREEXISTING_PARTIAL"}
    filefd = os.open(str(temp), os.O_CREAT | os.O_EXCL | os.O_WRONLY |
                     getattr(os, "O_NOFOLLOW", 0), 0o600)
    h = hashlib.sha256(); size = 0; start = time.monotonic()
    try:
        with os.fdopen(filefd, "wb") as out:
            request = urllib.request.Request(MODEL["uri"],
                headers={"User-Agent": "NOX-supercode-v12.8-exact-sha-stager"})
            with urllib.request.urlopen(request, timeout=25) as response:
                while True:
                    if time.monotonic() - start > 390:
                        raise Hold("HOLD_DOWNLOAD_TIME_LIMIT")
                    check_stop()
                    block = response.read(1024 * 1024)
                    if not block: break
                    size += len(block)
                    # Preserve the remaining disk reserve, not only the initial snapshot.
                    if size > MODEL["max_bytes"] or metrics()["disk_free_gib"] < 20:
                        raise Hold("HOLD_DOWNLOAD_SIZE_OR_DISK_RESERVE")
                    out.write(block); h.update(block)
            out.flush(); os.fsync(out.fileno())
        if h.hexdigest() != MODEL["sha256"]:
            raise Hold("HOLD_REMOTE_WEIGHT_SHA_MISMATCH")
        os.replace(temp, target)
        return {"state": "STAGED_SHA_MATCH_NOT_LOADED",
                "bytes": size, "sha256_match": True,
                "license": MODEL["license"], "role": MODEL["role"],
                "source": MODEL["repo"], "model_inference_pass": False}
    except Exception:
        try: temp.unlink()
        except OSError: pass
        raise

def main():
    report = {"schema": SCHEMA, "observed_at_utc": now(),
              "status": "HOLD", "source_status": "K1_NOT_YET_ATTESTED",
              "native_production_15": "NOT_ATTESTED", "S03_written": False,
              "COMBANK_accepted": False, "GPU_model_loaded": False,
              "models_retired": 0, "backups_deleted": 0,
              "reboot_performed": False, "steps": {}}
    try:
        count = preflight()
        report["registered_ids"] = count
        with LOCK.open("a+") as lk:
            try: fcntl.flock(lk.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: raise Hold("HOLD_ANOTHER_V128_RUN")
            report["resources_before"] = metrics()
            report["micro_roles"] = role_census()
            stages = [
                ("passport_verify", ["python3", "-I", str(DEPLOY / "nox_passport_runtime_v12_7.py"),
                    "--verify", "--deploy", str(DEPLOY)], 150),
                ("passport_install", ["python3", "-I", str(DEPLOY / "nox_passport_runtime_v12_7.py"),
                    "--install", "--deploy", str(DEPLOY), "--root", str(ROOT)], 150),
                ("k1_census", ["python3", "-I", str(DEPLOY / "nox_k1_megafast_census_v12.py"),
                    "--root", str(ROOT), "--once"], 95),
                ("metacognition", ["python3", "-I", str(DEPLOY / "nox_metacognition_v12.py"),
                    "--root", str(ROOT), "--once"], 50),
                ("self_governance", ["python3", "-I", str(DEPLOY / "nox_self_governance_v12_7.py"),
                    "--root", str(ROOT), "--once"], 50),
            ]
            for name, argv, budget in stages:
                check_stop()
                result = command(argv, budget)
                report["steps"][name] = result
                atomic(OUTPUT, report)
                if result["rc"] != 0 and name.startswith("passport"):
                    raise Hold("HOLD_" + name.upper())
            # The physical observer fleet is NOT the production task fleet.
            resources = metrics()
            if (resources["cgroup_ram_free_gib"] is not None and
                    resources["cgroup_ram_free_gib"] >= 18 and
                    resources["disk_free_gib"] >= 20):
                check_stop()
                report["steps"]["auto15_diagnostics"] = command([
                    "python3", "-I", str(DEPLOY / "nox_auto15_physical_observers_v12.py"),
                    "--boot"], 160)
            else:
                report["steps"]["auto15_diagnostics"] = {"state": "HOLD_RESOURCE_GATE"}
            atomic(OUTPUT, report)
            # One exact native first task, only via the already authorized owner.
            # Missing native source, STOP, S03 or COMBANK returns HOLD in incumbent code.
            check_stop()
            report["steps"]["native_first_task"] = command([
                "python3", "-I", str(DEPLOY / "nox_p1_first_native_v12_6_1.py"),
                "--once"], 120)
            atomic(OUTPUT, report)
            try:
                report["model_stage"] = stage_model()
            except Exception as exc:
                report["model_stage"] = {"state": "HOLD_STAGE_ERROR",
                                          "reason_type": type(exc).__name__}
            report["resources_after"] = metrics()
            report["source_status"] = "K1_SCRIPT_EXECUTED_REPORT_NOT_NATIVE_ACCEPTANCE"
            report["status"] = "PARTIAL_K1_APPLIED_NEEDS_OWNER_COMBANK_E2E"
            report["finished_at_utc"] = now()
            atomic(OUTPUT, report)
            print(json.dumps({"schema": SCHEMA, "status": report["status"],
                              "model_stage": report.get("model_stage"),
                              "native_first_task": report["steps"]["native_first_task"]["rc"],
                              "auto15_diagnostics": report["steps"]["auto15_diagnostics"].get("rc")},
                             ensure_ascii=False, sort_keys=True))
    except Exception as exc:
        report["status"] = "HOLD"
        report["hold_type"] = type(exc).__name__
        report["hold_reason"] = str(exc)[:180] if isinstance(exc, Hold) else "UNEXPECTED_RUNTIME_ERROR"
        report["finished_at_utc"] = now()
        try:
            if REPORTS.is_dir(): atomic(OUTPUT, report)
        except Exception: pass
        print(json.dumps({"schema": SCHEMA, "status": report["status"],
                          "reason": report["hold_reason"]}, ensure_ascii=False))
        return 75
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
