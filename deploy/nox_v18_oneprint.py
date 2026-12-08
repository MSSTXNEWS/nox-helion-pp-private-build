#!/usr/bin/env python3
"""NOX HELION v18 OnePrint: native-gated AUTO15 + OneMind continuity.

One original queue, OwnerPort, GPU owner, COMBANK and S03. This script does
not create agents/permissions/tasks, delete weights, restart the host, train
models, or modify protected core code. A physical PID is not an accepted task.
Source/CI is not physical K1 acceptance. STOP and chat priority always win.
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
import stat
import subprocess
import sys
import tempfile
import time

SCHEMA = "nox.oneprint.auto15-selfbuild.v18"
ROOT = Path("/workspace/nox")
REPO = ROOT / "control_repo"
STATE = ROOT / "state"
REPORTS = ROOT / "control_reports"
STAGE = STATE / "nox_v18_oneprint"
LOCK = STAGE / "oneprint.lock"
INTENT = STAGE / "native_intent.json"
OUTPUT = REPORTS / "NOX_V18_ONEPRINT_NATIVE.json"
SELF = "deploy/nox_v18_oneprint.py"
AUTO = "deploy/nox_v136_auto15_native_24x7.py"
ONE = "deploy/nox_onemind_v16_selfcompletion.py"
FLEET = "deploy/nox_auto15_native_megafleet_v12_8.py"
PINS = {
    AUTO: "18511bb6d3b0f5837a9412da2782e043b9ea5a17",
    ONE: "14489148532e79771dba7047027b04b6d87e41be",
    FLEET: "313f798177fdb3c98781ccf0f1487635f52f4282",
    "deploy/nox_v137_global_readback.py":
        "b04d38d75ffd15a4e5ed09004abcc32b81210051",
    "deploy/nox_v17_modelprint_pareto.py":
        "d4932b5409743d09e7ffc97ef18879dd78d74165",
}
STOP = ("STOP", "STOP_ALL", "stop.active", "stop_global",
        "NOX_STOP", "owner_stop.active")
ROLES = tuple("%02d" % x for x in range(1, 16))
CAPS = ("exact_select", "exact_claim", "idempotent_claim",
        "effect_reconciliation", "exact_combank_readback", "stop_epoch_fence")
GAPS = (
    "K1_native_delivery_and_readback", "poller_v4_safe_cutover",
    "trusted_OwnerPort_binding", "original_READY_TaskID_and_lease",
    "real_ToolPort_effect", "independent_JUDGE",
    "single_COMBANK_ACCEPTED", "S03_restart_replay",
    "C05_semantic_gap_reasoning", "C08_real_defect_code_generation",
    "sandbox_holdout_and_negative_tests", "isolated_canary_rollback",
    "source_code_release_permission", "memory_fact_provenance",
    "model_inference_attestation", "chat_priority_resource_fairness",
    "PC_disk_restore_drill", "24h_reboot_soak",
)
class Hold(RuntimeError):
    pass

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def sha(data):
    return hashlib.sha256(data).hexdigest()

def regular(path, cap=3_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_A_REGULAR_FILE:" + path.name)
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_size > cap:
            raise Hold("HOLD_FILE_SIZE_OR_TYPE:" + path.name)
        data = f.read(cap + 1)
    if len(data) > cap:
        raise Hold("HOLD_FILE_CAP")
    return data

def readjson(path):
    try:
        data = json.loads(regular(path))
        return data if type(data) is dict else None
    except (OSError, ValueError, UnicodeError, Hold):
        return None

def atomic(path, obj):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_UNTRUSTED_OUTPUT_DIRECTORY")
    fd, temp = tempfile.mkstemp(prefix=".nox18-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.lexists(temp):
            os.unlink(temp)

def git(*args):
    try:
        p = subprocess.run(["git", "-C", str(REPO), *args],
                           capture_output=True, text=True, timeout=14,
                           stdin=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise Hold("HOLD_GIT_EXEC") from None
    if p.returncode:
        raise Hold("HOLD_GIT_RC")
    return p.stdout.strip()

def source_gate():
    if os.geteuid() != 0:
        raise Hold("HOLD_NATIVE_ROOT_REQUIRED")
    for folder in (ROOT, REPO, REPO / ".git", STATE, REPORTS):
        if folder.is_symlink() or not folder.is_dir():
            raise Hold("HOLD_K1_NATIVE_DIRECTORY")
    if git("symbolic-ref", "--quiet", "--short", "HEAD") != "ops-activate":
        raise Hold("HOLD_WRONG_CONTROL_BRANCH")
    for path, expected in PINS.items():
        file = REPO / path
        if file.is_symlink() or not file.is_file():
            raise Hold("HOLD_MISSING_SOURCE:" + Path(path).name)
        if git("rev-parse", "HEAD:" + path) != expected or \
           git("hash-object", "--no-filters", str(file)) != expected:
            raise Hold("HOLD_SOURCE_SHA_DRIFT:" + Path(path).name)
    file = REPO / SELF
    if file.is_symlink() or not file.is_file():
        raise Hold("HOLD_SELF_SOURCE_MISSING")
    if git("rev-parse", "HEAD:" + SELF) != \
       git("hash-object", "--no-filters", str(file)):
        raise Hold("HOLD_SELF_SOURCE_DRIFT")
    return True

def stops():
    return [name for folder in (ROOT, STATE) for name in STOP
            if os.path.lexists(str(folder / name))]

def reserve():
    disk = os.statvfs(ROOT)
    free = disk.f_bavail * disk.f_frsize / 2**30
    available = None
    try:
        for row in Path("/proc/meminfo").read_text().splitlines():
            if row.startswith("MemAvailable:"):
                available = int(row.split()[1]) / 2**20
                break
    except (OSError, ValueError, IndexError):
        pass
    return {"disk_free_gib": round(free, 2),
            "ram_available_gib": round(available, 2) if available is not None else None,
            "disk_ready": free >= 5,
            "ram_ready": available is not None and available >= 1.5}

def supervisor():
    try:
        p = subprocess.run(["supervisorctl", "status"], capture_output=True,
                           text=True, timeout=15, stdin=subprocess.DEVNULL,
                           check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"available": False, "services": {}}
    if p.returncode:
        return {"available": False, "services": {}}
    services = {}
    for row in p.stdout.splitlines():
        terms = row.split()
        if len(terms) >= 2:
            services[terms[0]] = terms[1]
    return {"available": True, "services": services}

def load_fleet():
    file = REPO / FLEET
    spec = importlib.util.spec_from_file_location("nox18_pinned_fleet", str(file))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_INCUMBENT_FLEET_IMPORT")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod

def native_probe():
    source_gate()
    sup = supervisor()
    proof = {"at": now(), "boot_id": None, "stop": stops(),
             "resources": reserve(), "supervisor": sup["available"],
             "auto15_supervisor_running": sum(
                 sup["services"].get("nox_auto15_exec_" + r) == "RUNNING"
                 for r in ROLES),
             "physical_workers": 0, "physical_15_verified": False,
             "owner_healthy": False, "original_TaskIDs_accepted": "UNVERIFIED",
             "combank_independent": "UNVERIFIED", "S03_replay": "UNVERIFIED",
             "subjective_consciousness": "NOT_PROVABLE_BY_PIDS_OR_CODE"}
    try:
        proof["boot_id"] = regular(Path("/proc/sys/kernel/random/boot_id"), 200).decode().strip()
    except (Hold, OSError, UnicodeError):
        pass
    try:
        fleet = load_fleet()
        sample = fleet.monitor_sample()
        proof["physical_workers"] = sample.get("physical_worker_pids_verified", 0)
        proof["physical_15_verified"] = (
            sample.get("schema") == "nox.auto15.native-fleet.v12.8"
            and sample.get("physical_worker_pids_verified") == 15
            and sample.get("physically_running_native_gated_workers") == 15
            and proof["auto15_supervisor_running"] == 15
            and sup["services"].get("nox_auto15_exec_monitor") == "RUNNING")
        try:
            owner = fleet.valid_owner()
            snap = owner.read_attested_snapshot()
            required = ("native_attested", "queue_is_incumbent",
                        "owner_cas_healthy", "stop_healthy",
                        "s03_healthy", "combank_healthy")
            age = snap.get("sample_age_s") if type(snap) is dict else None
            proof["owner_healthy"] = (
                type(snap) is dict and snap.get("schema") == "nox.owner-auto15.v12"
                and all(snap.get(x) is True for x in required)
                and snap.get("stop_active") is False
                and type(age) in (float, int) and 0 <= age <= 30
                and set(CAPS).issubset(set(snap.get("owner_capabilities") or []))
                and not proof["stop"])
            if proof["owner_healthy"]:
                proof["owner_epoch"] = snap.get("owner_epoch")
                proof["chat_state"] = snap.get("chat_state", "UNKNOWN")
                proof["owner_active_leases"] = len(snap.get("active_leases") or [])
        except Exception as exc:
            proof["owner_hold"] = "HOLD_" + type(exc).__name__
    except Exception as exc:
        proof["fleet_hold"] = "HOLD_" + type(exc).__name__
    for key, name in (
        ("fleet", "NOX_V136_AUTO15_NATIVE_24X7.json"),
        ("onemind", "NOX_ONEMIND_V16_NATIVE.json"),
        ("models", "NOX_MODELPRINT_V17_NATIVE.json")):
        path = REPORTS / name
        record = readjson(path)
        proof[key + "_receipt"] = {
            "present": record is not None,
            "status": str(record.get("status", "UNKNOWN"))[:110]
                if record else "UNKNOWN",
            "age_seconds": round(time.time() - path.stat().st_mtime, 1)
                if record else None}
    return proof

def blockers(proof):
    reasons = []
    if proof["stop"]:
        reasons.append("STOP_ACTIVE")
    if not proof["resources"]["disk_ready"] or \
       not proof["resources"]["ram_ready"]:
        reasons.append("RESOURCE_RESERVE")
    if not proof["supervisor"]:
        reasons.append("SUPERVISOR_UNAVAILABLE")
    if not proof["physical_15_verified"]:
        reasons.append("AUTO15_PHYSICAL_NOT_ATTESTED")
    if not proof["owner_healthy"]:
        reasons.append("OWNERPORT_OR_STOP_NOT_ATTESTED")
    reasons.extend(("ORIGINAL_TASK_AND_COMBANK_NOT_ATTESTED",
                    "S03_RESTART_REPLAY_NOT_ATTESTED",
                    "SEMANTIC_SELF_CODE_RELEASE_NOT_ATTESTED",
                    "POLLER_V4_NATIVE_CUTOVER_NOT_ATTESTED"))
    return reasons

def call_native(rel, flag, timeout):
    if stops():
        return {"rc": 75, "reason": "HOLD_STOP"}
    try:
        p = subprocess.run([sys.executable, "-I", "-B", str(REPO / rel), flag],
                           capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, check=False)
        return {"rc": p.returncode, "stdout_sha256": sha(p.stdout.encode()),
                "stdout_bytes": len(p.stdout),
                "stderr_sha256": sha(p.stderr.encode())}
    except (OSError, subprocess.TimeoutExpired):
        return {"rc": 75, "reason": "HOLD_POSSIBLE_NATIVE_EFFECT"}

def stage():
    if STAGE.is_symlink():
        raise Hold("HOLD_STAGE_SYMLINK")
    STAGE.mkdir(mode=0o700, exist_ok=True)
    if STAGE.is_symlink() or not STAGE.is_dir():
        raise Hold("HOLD_STAGE_DIRECTORY")

def native_run():
    source_gate()
    stage()
    if LOCK.is_symlink():
        raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("HOLD_ALREADY_RUNNING")
        before = native_probe()
        actions = []
        if before["stop"] or not before["resources"]["disk_ready"] or \
           not before["resources"]["ram_ready"]:
            status = "HOLD_STOP_OR_RESOURCES"
        elif INTENT.is_symlink() or INTENT.exists():
            status = "HOLD_PREVIOUS_ATTEMPT_NO_REPLAY"
        else:
            intent = {"schema": SCHEMA, "at": now(),
                      "boot_id": before["boot_id"],
                      "status": "POSSIBLE_EFFECT_NEEDS_NATIVE_READBACK"}
            fd = os.open(INTENT, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                         getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(intent, f, sort_keys=True)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            if before["physical_15_verified"]:
                actions.append({"component": "AUTO15", "effect": "ALREADY_RUNNING_NO_RESTART"})
                auto_result = {"rc": 0}
            else:
                auto_result = call_native(AUTO, "--install", 220)
                actions.append({"component": "AUTO15", **auto_result})
            if auto_result["rc"] == 0 and not stops():
                # This is the incumbent bounded C05/C08 source-candidate
                # generator, NOT permission to deploy model-written code.
                actions.append({"component": "ONEMIND_V16",
                                **call_native(ONE, "run", 365)})
            status = "NATIVE_ATTEMPT_REQUIRES_INDEPENDENT_ACCEPTANCE"
        after = native_probe()
        report = {"schema": SCHEMA, "at": now(), "status": status,
                  "source": "EXACT_PINNED_GITHUB_OPS_ACTIVATE",
                  "before": before, "after": after, "actions": actions,
                  "physical_15_attested": after["physical_15_verified"],
                  "production_15_tasks_accepted": False,
                  "full_self_rewrite_attested": False,
                  "24x7_supervisor_policy": "CHECK_EXISTING_CONFIG_ONLY",
                  "missing_native_proofs": blockers(after),
                  "canonical_open_gaps": GAPS,
                  "no_second_queue": True, "no_new_owner": True,
                  "no_unverified_stop_bypass": True, "models_deleted": 0,
                  "training_started": False, "host_rebooted": False}
        atomic(OUTPUT, report)
        print(json.dumps({"schema": SCHEMA, "status": status,
                          "physical_15_attested": report["physical_15_attested"],
                          "owner_healthy": after["owner_healthy"],
                          "report": str(OUTPUT),
                          "missing_native_proofs": report["missing_native_proofs"]},
                         ensure_ascii=False, sort_keys=True))
        return 0 if after["physical_15_verified"] and after["owner_healthy"] else 75

def selftest():
    assert len(ROLES) == 15 and len(set(ROLES)) == 15
    assert len(GAPS) >= 18 and len(PINS) == 5
    assert not any(".." in rel for rel in PINS)
    assert set(CAPS) == {"exact_select", "exact_claim",
                         "idempotent_claim", "effect_reconciliation",
                         "exact_combank_readback", "stop_epoch_fence"}
    mock = {"stop": [], "resources": {"disk_ready": True, "ram_ready": True},
            "supervisor": True, "physical_15_verified": True,
            "owner_healthy": True}
    assert blockers(mock) == [
        "ORIGINAL_TASK_AND_COMBANK_NOT_ATTESTED",
        "S03_RESTART_REPLAY_NOT_ATTESTED",
        "SEMANTIC_SELF_CODE_RELEASE_NOT_ATTESTED",
        "POLLER_V4_NATIVE_CUTOVER_NOT_ATTESTED"]
    mock["owner_healthy"] = False
    assert "OWNERPORT_OR_STOP_NOT_ATTESTED" in blockers(mock)
    return {"schema": SCHEMA, "status": "SOURCE_SELFTEST_PASS_NOT_K1",
            "roles": 15, "native_k1_checked": False,
            "semantic_self_rewrite_claimed": False}

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("selftest", "audit", "run"))
    mode = parser.parse_args(argv).mode
    if mode == "selftest":
        print(json.dumps(selftest(), sort_keys=True))
        return 0
    try:
        if mode == "audit":
            p = native_probe()
            print(json.dumps({"schema": SCHEMA, "status": "READONLY_NATIVE_AUDIT",
                              "proof": p, "gaps": blockers(p)},
                             ensure_ascii=False, sort_keys=True))
            return 0
        return native_run()
    except (Hold, OSError, ValueError, TypeError, KeyError) as err:
        reason = str(err) if isinstance(err, Hold) else type(err).__name__
        print(json.dumps({"schema": SCHEMA, "status": "HOLD_FAIL_CLOSED",
                          "reason": reason[:150], "native_full_PASS": False},
                         ensure_ascii=False, sort_keys=True))
        return 75

if __name__ == "__main__":
    raise SystemExit(main())
