#!/usr/bin/env python3
"""NOX HELION v13.5 native continuation — fail-closed K1 activation.

Never creates a second control poller, owner, queue, GPU lease, memory store
or service manager. Reuses pinned native v12.12/v13.3/v13.4 commands only.
Public control slots may reconcile or stage four authenticated micro-weights;
only an interactive native owner may request a full host OS reboot.

Absence of a receipt is NOT proof an operation did not happen.
Neither the 91-item source catalog nor a running PID proves full integration.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path("/workspace/nox")
CHECKOUT = ROOT / "control_repo"
STATE = ROOT / "state"
REPORTS = ROOT / "control_reports"
OUTPUT = REPORTS / "NOX_V135_ACTIVATION.json"
LOCK = STATE / "nox_v135_activation.lock"
SCHEMA = "nox.native.activation.v13.5"
STOP_NAMES = ("STOP", "STOP_ALL", "stop.active", "stop_global",
              "NOX_STOP", "owner_stop.active")
CORE = ("nox_autonomic_a_v12", "nox_autonomic_b_v12",
        "nox_autonomic_c_v12", "nox_selfmodel_v1",
        "nox_metacognition_v12")
SOURCE = {
    "deploy/nox_v134_reconcile_oneprint.py": "85fd934f24a78f07c89e3ed3756092b199314b3f",
    "deploy/nox_megafinish_v13_4.py": "ff7dfc7768886f61ddfdf0f6f5fee3a5f5b8d0c0",
    "deploy/nox_k1_megapatch_auto15_v13_3.py": "cfb7ff4766248fb5c5818f9c069adac148e2f68c",
    "deploy/nox_auto15_native_megafleet_v12_8.py": "313f798177fdb3c98781ccf0f1487635f52f4282",
    "deploy/nox_megarelease_v12_12.py": "3ca458f2fd71d531863b0f641957b17be97a9616",
    "deploy/nox_global_cleanup_v13_3.py": "5b4cbba7209991dcb756770f1feabf1e2745472e",
    "deploy/nox_dl100_exact_clean.py": "44dd46da17a1d1c35f4a27f04a9b978332d4bcb1",
    "deploy/nox_supercode_v12_contract.json": "d8c0dce6d8be7173b8767b00b2b96c66a392f725",
    "deploy/model_map.json": "f45b6bed31d3008762f4539ae68acc06b62f465f",
}
READBACKS = (
    "NOX_V1212_PREPARE.json", "NOX_V1212_DOWNLOAD.json",
    "NOX_V1212_BOOT.json", "NOX_V1212_SMOKE.json",
    "NOX_V1212_RETIRE.json", "NOX_V1212_FINAL.json",
    "NOX_AUTO15_MEGA_V13_3.json", "NOX_MEGAFINISH_V13_4.json",
    "NOX_V134_MEGAPRINT_READBACK.json",
    "NOX_V13_3_GLOBAL_CLEAN.json", "NOX_V134_ONEPRINT_RECONCILE.json",
)
ONEPRINT = CHECKOUT / "deploy/nox_v134_reconcile_oneprint.py"
RELEASE = CHECKOUT / "deploy/nox_megarelease_v12_12.py"
FLEET = CHECKOUT / "deploy/nox_auto15_native_megafleet_v12_8.py"
MAX_READ = 3_600_000

class Hold(RuntimeError):
    pass

def iso():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def safe_bytes(path, limit=MAX_READ):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_REGULAR:" + path.name)
    fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        s = os.fstat(stream.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size > limit:
            raise Hold("HOLD_BAD_FILE:" + path.name)
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Hold("HOLD_OVERSIZE:" + path.name)
    return data

def safe_json(path, limit=MAX_READ):
    value = json.loads(safe_bytes(path, limit))
    if type(value) is not dict:
        raise Hold("HOLD_JSON_NOT_OBJECT:" + path.name)
    return value

def atomic(path, value):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_OUTPUT_PATH")
    fd, temp = tempfile.mkstemp(prefix=".nox-v135-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def check_native_root():
    for path in (ROOT, CHECKOUT, STATE, REPORTS):
        if path.is_symlink() or not path.is_dir():
            raise Hold("HOLD_NOT_K1:" + path.name)
    if not (CHECKOUT / ".git").is_dir():
        raise Hold("HOLD_NO_GIT_CHECKOUT")
    p = subprocess.run(["git", "-C", str(CHECKOUT), "symbolic-ref", "--short", "HEAD"],
                       capture_output=True, text=True, timeout=10)
    if p.returncode or p.stdout.strip() != "ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")

def verify_sources():
    out = {}
    for rel, expected in SOURCE.items():
        local = CHECKOUT / rel
        safe_bytes(local)
        try:
            a = subprocess.run(["git", "-C", str(CHECKOUT), "rev-parse", "--verify",
                                "HEAD:" + rel], capture_output=True, text=True,
                               timeout=10, stdin=subprocess.DEVNULL)
            b = subprocess.run(["git", "-C", str(CHECKOUT), "hash-object", "--no-filters",
                                str(local)], capture_output=True, text=True,
                               timeout=10, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            raise Hold("HOLD_GIT_EXECUTION:" + rel)
        if a.returncode or b.returncode or a.stdout.strip() != expected or b.stdout.strip() != expected:
            raise Hold("HOLD_PIN_MISMATCH:" + rel)
        out[rel] = expected
    return out

def stops():
    return [n for n in STOP_NAMES if (STATE / n).exists() or (STATE / n).is_symlink()]

def resources():
    d = os.statvfs(str(ROOT))
    free = d.f_bavail * d.f_frsize / 2**30
    mems = []
    m = Path("/sys/fs/cgroup")
    try:
        lim = (m / "memory.max").read_text().strip()
        if lim.isdigit():
            used = int((m / "memory.current").read_text().strip())
            mems.append(max(0, (int(lim)-used)/2**30))
    except (OSError, ValueError):
        pass
    try:
        line = next(r for r in Path("/proc/meminfo").read_text().splitlines()
                    if r.startswith("MemAvailable:"))
        mems.append(int(line.split()[1])/2**20)
    except (OSError, ValueError, StopIteration, IndexError):
        pass
    return {"disk_free_gib": round(free, 2),
            "ram_available_gib": round(min(mems), 2) if mems else None}

def supervisor():
    try:
        p = subprocess.run(["supervisorctl", "status"], capture_output=True,
                           text=True, timeout=12, stdin=subprocess.DEVNULL)
        if p.returncode:
            return {"status": "HOLD_SUPERVISOR_EXIT", "core": {}, "states": {}}
        states = {}
        for line in p.stdout[:180_000].splitlines():
            parts = line.split()
            if len(parts) >= 2:
                states[parts[0]] = parts[1]
        core = {name: states.get(name, "ABSENT") for name in CORE}
        return {"status": "OBSERVED", "core": core,
                "all_core_running": all(x == "RUNNING" for x in core.values()),
                "poller": states.get("nox_control_poll", "UNKNOWN"),
                "fatal_or_backoff": sum(x in ("FATAL", "BACKOFF") for x in states.values()),
                "worker_running": sum(x == "RUNNING" and name.startswith("nox_auto15_exec_")
                                      for name, x in states.items())}
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "HOLD_SUPERVISOR_UNAVAILABLE", "core": {}, "states": {}}

def receipts():
    result = {}
    for name in READBACKS:
        path = REPORTS / name
        if not path.exists() and not path.is_symlink():
            result[name] = {"state": "ABSENT_NOT_PROOF_OF_NO_EFFECT"}
            continue
        try:
            d = safe_json(path)
            result[name] = {"state": "OBSERVED", "status": str(d.get("status", "UNKNOWN"))[:160],
                            "schema": str(d.get("schema", "UNKNOWN"))[:130],
                            "age_seconds": round(time.time()-path.stat().st_mtime, 1),
                            "sha256": sha256(safe_bytes(path))}
        except (OSError, TypeError, ValueError, Hold):
            result[name] = {"state": "HOLD_UNTRUSTED_OR_UNREADABLE"}
    return result

def poller_cursor(slot):
    try:
        h = safe_json(STATE / "control_hashes.json", 250_000)
        return "OBSERVED_ATTEMPT" if slot in h else "ABSENT_IN_CURSOR"
    except (OSError, ValueError, TypeError, Hold):
        return "UNKNOWN"

def task_model_registry():
    reg = safe_json(CHECKOUT / "deploy/nox_supercode_v12_contract.json", 3_000_000)
    rows = reg.get("entries")
    if type(rows) is not list or len(rows) != 4524 or len(reg.get("namespace_codes", {})) != 74:
        raise Hold("HOLD_SUPERCODE_REGISTRY")
    model_path = CHECKOUT / "deploy/model_map.json"
    models = json.loads(safe_bytes(model_path))
    if type(models) is not list or len(models) != 91:
        raise Hold("HOLD_MODEL_CATALOG")
    tiers = {x: 0 for x in ("vram", "ram", "cpu")}
    for row in models:
        if type(row) is not dict or row.get("tier") not in tiers:
            raise Hold("HOLD_MODEL_ROW")
        tiers[row["tier"]] += 1
    if tiers != {"vram":18,"ram":29,"cpu":44}:
        raise Hold("HOLD_MODEL_TIERS")
    # Manifest existence check only: never claim that 91 weights were installed.
    return {"code_ids": len(rows), "namespaces": len(reg["namespace_codes"]),
            "model_records": len(models), "tiers": tiers,
            "model_weight_sha_verified": False, "models_loaded": "UNKNOWN"}

def live_selfwork():
    try:
        source = safe_bytes(CHECKOUT / "deploy/razum/selfwork.py", 3_000_000)
        installed = safe_bytes(ROOT / "razum/selfwork.py", 3_000_000)
        return {"status": "READ_ONLY", "sha_equal": sha256(source) == sha256(installed),
                "source_sha256": sha256(source), "live_sha256": sha256(installed)}
    except (OSError, Hold):
        return {"status": "NOT_ATTESTED"}

def owner_idle():
    # Trusted factory must validate native binding, sha and full permission contract.
    spec = importlib.util.spec_from_file_location("nox_incumbent_fleet", str(FLEET))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_OWNER_FLEET_IMPORT")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    try:
        port = mod.valid_owner()
        snap = port.read_attested_snapshot()
    except Exception as e:
        raise Hold("HOLD_OWNER_NOT_ATTESTED:" + type(e).__name__)
    if type(snap) is not dict or snap.get("schema") != "nox.owner-auto15.v12":
        raise Hold("HOLD_OWNER_SCHEMA")
    for key in ("native_attested", "queue_is_incumbent", "owner_cas_healthy",
                "stop_healthy", "s03_healthy", "combank_healthy"):
        if snap.get(key) is not True:
            raise Hold("HOLD_OWNER_HEALTH:" + key)
    if snap.get("stop_active") is not False:
        raise Hold("HOLD_OWNER_STOP")
    if type(snap.get("sample_age_s")) not in (int,float) or not 0 <= snap["sample_age_s"] <= 30:
        raise Hold("HOLD_OWNER_STALE")
    if snap.get("chat_state") != "IDLE" or type(snap.get("chat_idle_stable_pulses")) is not int or snap["chat_idle_stable_pulses"] < 3:
        raise Hold("HOLD_CHAT_ACTIVE")
    if type(snap.get("active_leases")) is not list or snap["active_leases"]:
        raise Hold("HOLD_ACTIVE_LEASES")
    for key in ("owner_epoch", "stop_epoch", "queue_revision"):
        if type(snap.get(key)) is not int or snap[key] < 1:
            raise Hold("HOLD_OWNER_EPOCH")
    return {"owner_epoch": snap["owner_epoch"], "stop_epoch": snap["stop_epoch"],
            "queue_revision": snap["queue_revision"], "active_leases": 0,
            "chat": "IDLE", "native_attested": True}

def run_native(argv, timeout):
    started = time.monotonic()
    proc = None
    try:
        proc = subprocess.Popen(argv, cwd=str(ROOT), stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                start_new_session=True)
        stdout, _ = proc.communicate(timeout=timeout)
        return {"exit_code": proc.returncode,
                "duration_s": round(time.monotonic()-started, 1),
                "stdout_sha256": sha256(stdout), "stdout_bytes": len(stdout)}
    except subprocess.TimeoutExpired:
        if proc is not None:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass
        return {"exit_code":124, "reason":"HOLD_TIMEOUT_POSSIBLE_EFFECT"}
    except OSError:
        return {"exit_code":125, "reason":"HOLD_PROCESS_START_FAILED"}

def action_reconcile(report):
    if report["stop"]:
        raise Hold("HOLD_STOP_ACTIVE")
    prior = report["receipts"]["NOX_V134_ONEPRINT_RECONCILE.json"]
    if prior["state"] != "ABSENT_NOT_PROOF_OF_NO_EFFECT":
        report["action"] = {"kind": "RECONCILE", "state": "NO_BLIND_REPLAY",
                            "previous": prior["status"] if "status" in prior else prior["state"]}
        return
    if poller_cursor("slot97661.cmd") != "ABSENT_IN_CURSOR" or (REPORTS/"slot97661.txt").exists():
        report["action"] = {"kind": "RECONCILE", "state": "HOLD_PREVIOUS_ATTEMPT_UNKNOWN"}
        return
    if (STATE/"nox_v135_reconcile_intent.json").exists():
        raise Hold("HOLD_EXISTING_RECONCILE_INTENT")
    available = report["resources"]
    if available["disk_free_gib"] < 5 or available["ram_available_gib"] is None or available["ram_available_gib"] < 1.5:
        raise Hold("HOLD_RECONCILE_RESOURCE")
    # Existing v13.4 already decides if it may safely restart/clean.
    atomic(STATE/"nox_v135_reconcile_intent.json", {
        "schema":SCHEMA, "at":iso(), "status":"UNKNOWN_UNTIL_READBACK",
        "only_existing_executor":"deploy/nox_v134_reconcile_oneprint.py"})
    effect = run_native([sys.executable,"-I","-B",str(ONEPRINT),"--apply"], 765)
    report["action"] = {"kind":"RECONCILE_EXISTING", "state":"ATTEMPTED_NOT_ACCEPTED",
                        **effect}
    try:
        proof = safe_json(REPORTS/"NOX_V134_ONEPRINT_RECONCILE.json")
        report["action"]["native_report_status"] = str(proof.get("status", "UNKNOWN"))[:100]
    except (OSError, Hold, ValueError, TypeError):
        report["action"]["native_report_status"] = "UNKNOWN"

def safe_to_stage_micro(report):
    if report["stop"]:
        raise Hold("HOLD_STOP_ACTIVE")
    resources = report["resources"]
    if resources["disk_free_gib"] < 43 or resources["ram_available_gib"] is None or resources["ram_available_gib"] < 4:
        raise Hold("HOLD_MICRO_DOWNLOAD_RESERVE")
    r = report["receipts"]["NOX_V1212_DOWNLOAD.json"]
    if r["state"] != "ABSENT_NOT_PROOF_OF_NO_EFFECT":
        raise Hold("HOLD_PREVIOUS_DOWNLOAD_EFFECT_OR_REPORT")
    if poller_cursor("slot97651.cmd") != "ABSENT_IN_CURSOR":
        raise Hold("HOLD_DOWNLOAD_CURSOR_UNKNOWN_OR_ATTEMPTED")
    if (REPORTS/"slot97651.txt").exists():
        raise Hold("HOLD_DOWNLOAD_SLOT_LOG_EXISTS")
    if (STATE/"nox_v135_micro_intent.json").exists():
        raise Hold("HOLD_PREVIOUS_MICRO_INTENT")
    pre = safe_json(REPORTS/"NOX_V1212_PREPARE.json")
    if pre.get("schema") != "nox.native.release.stage.v12.12" or pre.get("status") != "PREPARED":
        raise Hold("HOLD_PREPARE_RECEIPT_INVALID")
    if type(pre.get("updated_epoch")) not in (int,float) or not 0 <= time.time()-pre["updated_epoch"] < 3*3600:
        raise Hold("HOLD_PREPARE_STALE")
    if pre.get("source_sha256") != sha256(safe_bytes(RELEASE)):
        raise Hold("HOLD_RELEASE_SOURCE_CHANGED")
    owner_idle()
    return {"attempt":pre.get("attempt"), "resource_gate":"43GiB_disk_4GiB_RAM",
            "model_scope":"FOUR_PINNED_MICROS_ONLY"}

def action_micros(report):
    info = safe_to_stage_micro(report)
    atomic(STATE/"nox_v135_micro_intent.json", {
        "schema":SCHEMA, "at":iso(), "status":"UNKNOWN_UNTIL_READBACK",
        "executor":"deploy/nox_megarelease_v12_12.py --phase download",
        "attempt":info["attempt"]})
    x = run_native([sys.executable,"-I","-B",str(RELEASE),"--phase","download"], 750)
    report["action"] = {"kind":"STAGE_FOUR_MICROS_EXISTING_RELEASE",
                        "state":"ATTEMPTED_NOT_ACCEPTED", **x}
    try:
        proof = safe_json(REPORTS/"NOX_V1212_DOWNLOAD.json")
        report["action"]["native_report_status"] = str(proof.get("status", "UNKNOWN"))[:100]
    except (OSError, ValueError, TypeError, Hold):
        report["action"]["native_report_status"] = "UNKNOWN"

def reboot_eligibility(report):
    if report["stop"]:
        raise Hold("HOLD_STOP_ACTIVE")
    if not report["supervisor"].get("all_core_running"):
        raise Hold("HOLD_CORE_HEALTH_FOR_HOST_REBOOT")
    if report["supervisor"].get("fatal_or_backoff", 0):
        raise Hold("HOLD_SUPERVISOR_FAILURES")
    if report["supervisor"].get("poller") != "RUNNING":
        raise Hold("HOLD_CONTROL_POLLER_NOT_RUNNING")
    r = report["receipts"]["NOX_V134_MEGAPRINT_READBACK.json"]
    if (r.get("status") != "CORE_LIVE_15_WORKERS_CHAT_INFERRED_NOT_FULL_AUTONOMY"
        or r.get("age_seconds", 1e99) < 0 or r.get("age_seconds",1e99) > 1800):
        raise Hold("HOLD_NO_RECENT_NATIVE_SMOKE")
    res = report["resources"]
    if res["disk_free_gib"] < 10 or res["ram_available_gib"] is None or res["ram_available_gib"] < 2:
        raise Hold("HOLD_REBOOT_RESOURCE")
    return owner_idle()

def host_reboot(report):
    # NEVER reachable from the public poller slots: direct root console only.
    if os.geteuid() != 0 or not sys.stdin.isatty() or not sys.stdout.isatty():
        raise Hold("HOLD_DIRECT_INTERACTIVE_ROOT_REQUIRED")
    pre = reboot_eligibility(report)
    print("HOST REBOOT affects NON-NOX workloads. Type REBOOT K1 to confirm:", flush=True)
    if input().strip() != "REBOOT K1":
        raise Hold("HOLD_OPERATOR_NOT_CONFIRMED")
    if stops():
        raise Hold("HOLD_STOP_CHANGED")
    again = owner_idle()
    if any(pre[k] != again[k] for k in ("owner_epoch","stop_epoch","queue_revision")):
        raise Hold("HOLD_OWNER_CHANGED_DURING_CONFIRMATION")
    marker = STATE/"nox_v135_host_reboot_intent.json"
    if marker.exists() or marker.is_symlink():
        raise Hold("HOLD_PREVIOUS_HOST_REBOOT_INTENT")
    atomic(marker, {"schema":SCHEMA,"at":iso(),"status":"REBOOT_REQUEST_UNKNOWN_UNTIL_NEW_BOOT_ID",
                    "owner_snapshot":again})
    # Explicit, locally confirmed OS reboot. Success is not inferred from rc.
    attempt = run_native(["systemctl","reboot","--no-wall"], 12)
    report["action"] = {"kind":"HOST_REBOOT", "state":"REQUESTED_NOT_ATTESTED", **attempt}

def audit():
    check_native_root()
    result = {"schema":SCHEMA, "timestamp_utc":iso(), "status":"SOURCE_CHECK_PENDING",
              "host_rebooted":False, "models_downloaded":0, "files_deleted":0,
              "native_combank_accepted":False, "full_autonomy_accepted":False}
    result["source_pins"] = verify_sources()
    result["stop"] = stops()
    result["resources"] = resources()
    result["supervisor"] = supervisor()
    result["registry"] = task_model_registry()
    result["selfwork"] = live_selfwork()
    result["receipts"] = receipts()
    result["status"] = "SOURCE_VERIFIED_K1_NATIVE_EFFECTS_NOT_ALL_ATTESTED"
    return result

def selftest():
    mock = {"stop":[], "resources":{"disk_free_gib":12,"ram_available_gib":3},
            "receipts":{name:{"state":"ABSENT_NOT_PROOF_OF_NO_EFFECT"} for name in READBACKS},
            "supervisor":{"all_core_running":True,"poller":"RUNNING","fatal_or_backoff":0}}
    try:
        safe_to_stage_micro(mock)
    except Hold as exc:
        assert str(exc) == "HOLD_MICRO_DOWNLOAD_RESERVE"
    else:
        raise AssertionError("LOW_DISK_ACCEPTED")
    mock["stop"] = ["STOP"]
    try:
        reboot_eligibility(mock)
    except Hold as exc:
        assert str(exc) == "HOLD_STOP_ACTIVE"
    else:
        raise AssertionError("STOP_IGNORED")
    mock["stop"] = []
    try:
        reboot_eligibility(mock)
    except Hold as exc:
        assert str(exc) == "HOLD_NO_RECENT_NATIVE_SMOKE"
    else:
        raise AssertionError("REBOOT_WITHOUT_SMOKE")
    assert len(SOURCE) == 9 and len(READBACKS) == 11
    return {"schema":SCHEMA,"selftest":"PASS_PURE_GATES","checks":4,
            "K1":"NOT_PROBED","no_mock_pass_as_native":True}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode",required=True,
                        choices=("audit","reconcile","micros","reboot-host","selftest"))
    a = parser.parse_args()
    if a.mode == "selftest":
        print(json.dumps(selftest(),sort_keys=True));return 0
    check_native_root()
    if LOCK.is_symlink():
        raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as fd:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise Hold("HOLD_PARALLEL_ACTIVATION")
        result = {"schema":SCHEMA,"timestamp_utc":iso(),"requested_mode":a.mode,
                  "status":"HOLD", "host_rebooted":False,"files_deleted":0,
                  "models_downloaded":0,"full_autonomy_accepted":False,
                  "native_combank_accepted":False}
        try:
            result = audit()
            result["requested_mode"] = a.mode
            if a.mode == "reconcile":
                action_reconcile(result)
            elif a.mode == "micros":
                action_micros(result)
            elif a.mode == "reboot-host":
                host_reboot(result)
            if a.mode == "audit":
                result["status"] = "AUDIT_OBSERVED_NOT_FULL_AUTONOMY"
            else:
                action = result.get("action") or {}
                state = str(action.get("state", "UNKNOWN"))
                if state.startswith("HOLD") or state == "NO_BLIND_REPLAY":
                    result["status"] = "HOLD"
                    result["hold_reason"] = state
                elif action.get("exit_code", 0) != 0:
                    result["status"] = "HOLD"
                    result["hold_reason"] = "HOLD_NATIVE_EXECUTOR_RC_" + str(action["exit_code"])
                elif state == "REQUESTED_NOT_ATTESTED":
                    result["status"] = "HOST_REBOOT_REQUESTED_NOT_VERIFIED"
                elif state == "ATTEMPTED_NOT_ACCEPTED":
                    result["status"] = "EFFECT_ATTEMPTED_NOT_ACCEPTED"
                else:
                    result["status"] = "HOLD"
                    result["hold_reason"] = "HOLD_NO_VERIFIED_ACTION"
        except (Hold,OSError,ValueError,TypeError,subprocess.TimeoutExpired) as exc:
            result["status"] = "HOLD"
            result["hold_reason"] = str(exc) if isinstance(exc,Hold) else type(exc).__name__
        result["completed_at"] = iso()
        atomic(OUTPUT,result)
        print(json.dumps({"schema":SCHEMA,"mode":a.mode,"status":result["status"],
                          "reason":result.get("hold_reason"),
                          "action":result.get("action"),
                          "report":str(OUTPUT),
                          "full_autonomy_accepted":False},ensure_ascii=False,sort_keys=True))
        return 0 if result["status"] in (
            "AUDIT_OBSERVED_NOT_FULL_AUTONOMY",
            "EFFECT_ATTEMPTED_NOT_ACCEPTED",
            "HOST_REBOOT_REQUESTED_NOT_VERIFIED") else 75

if __name__ == "__main__":
    try:sys.exit(main())
    except (OSError,ValueError,TypeError,Hold) as exc:
        print(json.dumps({"schema":SCHEMA,"status":"HOLD",
                          "reason":str(exc) if isinstance(exc,Hold)
                          else type(exc).__name__},ensure_ascii=False))
        sys.exit(75)
