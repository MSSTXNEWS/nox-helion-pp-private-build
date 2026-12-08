#!/usr/bin/env python3
"""NOX HELION v19 OnePrint reconciler: 15 incumbent workers + bounded C08 stage.

ONE incumbent queue, OwnerPort, GPU owner, COMBANK, S03 and Supervisor.
No new scheduler, owner, queue, COMBANK writer, weights, host reboot, training
or automatic deployment of model-authored code. Never treat PID or CI as task
acceptance, and never retry an effect whose outcome is unknown.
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

SCHEMA = "nox.oneprint.reconcile.v19"
ROOT = Path("/workspace/nox")
CHECKOUT = ROOT / "control_repo"
STATE = ROOT / "state"
REPORTS = ROOT / "control_reports"
STAGE = STATE / "nox_v19_oneprint"
LOCK = STAGE / "oneprint.lock"
INTENT = STAGE / "auto15_attempt.json"
RECEIPT = REPORTS / "NOX_V19_ONEPRINT_NATIVE.json"
SELF = "deploy/nox_v19_oneprint.py"
V18 = "deploy/nox_v18_oneprint.py"
V16 = "deploy/nox_onemind_v16_selfcompletion.py"
AUTO = "deploy/nox_v136_auto15_native_24x7.py"
FLEET = "deploy/nox_auto15_native_megafleet_v12_8.py"
REG = "deploy/nox_supercode_v12_contract.json"
PINS = {
    V18: "73522b095a2b8fa72efe32b41fca01c03f0ec4c3",
    V16: "14489148532e79771dba7047027b04b6d87e41be",
    AUTO: "18511bb6d3b0f5837a9412da2782e043b9ea5a17",
    FLEET: "313f798177fdb3c98781ccf0f1487635f52f4282",
    REG: "d8c0dce6d8be7173b8767b00b2b96c66a392f725",
}
STOP = ("STOP", "STOP_ALL", "stop.active", "stop_global",
        "NOX_STOP", "owner_stop.active")
GATES = (
    "K1_NATIVE_DELIVERY", "POLLER_PREACK_RECONCILED",
    "ONE_OWNER_CAS_LEASE_STOP", "15_UNIQUE_WORKER_PIDS_AND_HEARTBEATS",
    "ORIGINAL_READY_TASK", "REAL_TOOL_EFFECT",
    "INDEPENDENT_JUDGE", "COMBANK_SINGLE_WRITER_ACCEPTANCE",
    "S03_RESTART_REPLAY", "C05_SEMANTIC_SELF_REVIEW",
    "C08_PATCH_ON_ORIGINAL_TASK", "ISOLATED_HOLDOUT_TESTS",
    "BOUNDED_CANARY_AND_ROLLBACK", "PROTECTED_RELEASE_APPROVAL",
    "MODEL_ROUTING_AND_INFERENCE", "CHAT_PRIORITY_AND_GPU_FAIRNESS",
    "PRIVATE_NATIVE_RECEIPT", "24H_SOAK_AND_BACKUP_RESTORE",
)
class Hold(RuntimeError):
    pass

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

def digest(buf):
    return hashlib.sha256(buf).hexdigest()

def regular(path, cap=3_000_000):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_REGULAR:" + path.name)
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as f:
        m = os.fstat(f.fileno())
        if not stat.S_ISREG(m.st_mode) or m.st_size > cap:
            raise Hold("HOLD_FILE_KIND_OR_SIZE:" + path.name)
        data = f.read(cap + 1)
    if len(data) > cap:
        raise Hold("HOLD_FILE_CAP")
    return data

def readjson(path, cap=3_000_000):
    try:
        v = json.loads(regular(path, cap))
        return v if type(v) is dict else None
    except (OSError, UnicodeError, ValueError, Hold):
        return None

def atomic(path, data):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_UNTRUSTED_WRITE")
    fd, temp = tempfile.mkstemp(prefix=".nox-v19-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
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

def asbytes(x):
    return (json.dumps(x, ensure_ascii=False, sort_keys=True,
                       allow_nan=False, separators=(",", ":")) + "\n").encode()

def stage_dir():
    if STAGE.is_symlink():
        raise Hold("HOLD_STAGE_SYMLINK")
    STAGE.mkdir(mode=0o700, exist_ok=True)
    if STAGE.is_symlink() or not STAGE.is_dir():
        raise Hold("HOLD_STAGE_DIR")

def git(*args):
    try:
        p = subprocess.run(["git", "-C", str(CHECKOUT), *args],
                           capture_output=True, text=True, timeout=16,
                           stdin=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise Hold("HOLD_GIT_EXEC") from None
    if p.returncode:
        raise Hold("HOLD_GIT_RC")
    return p.stdout.strip()

def source_gate():
    if os.geteuid() != 0:
        raise Hold("HOLD_NATIVE_ROOT")
    for p in (ROOT, CHECKOUT, CHECKOUT / ".git", STATE, REPORTS):
        if p.is_symlink() or not p.is_dir():
            raise Hold("HOLD_K1_DIRECTORY:" + p.name)
    if git("symbolic-ref", "--quiet", "--short", "HEAD") != "ops-activate":
        raise Hold("HOLD_CONTROL_BRANCH")
    for rel, expected in PINS.items():
        p = CHECKOUT / rel
        if p.is_symlink() or not p.is_file():
            raise Hold("HOLD_MISSING_SOURCE:" + Path(rel).name)
        if git("rev-parse", "HEAD:" + rel) != expected or \
           git("hash-object", "--no-filters", str(p)) != expected:
            raise Hold("HOLD_SOURCE_DRIFT:" + Path(rel).name)
    p = CHECKOUT / SELF
    if git("rev-parse", "HEAD:" + SELF) != \
       git("hash-object", "--no-filters", str(p)):
        raise Hold("HOLD_SELF_SOURCE_DRIFT")

def trusted_module(rel, name):
    if rel not in PINS:
        raise Hold("HOLD_MODULE_NOT_ALLOWED")
    spec = importlib.util.spec_from_file_location(name, str(CHECKOUT / rel))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_MODULE_LOADER")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def flags():
    return [s for base in (ROOT, STATE) for s in STOP
            if os.path.lexists(str(base / s))]

def reserve():
    v = os.statvfs(str(ROOT))
    disk = v.f_bavail * v.f_frsize / 2**30
    mems = []
    try:
        limit = (Path("/sys/fs/cgroup") / "memory.max").read_text().strip()
        usage = int((Path("/sys/fs/cgroup") / "memory.current").read_text())
        if limit.isdigit():
            mems.append(max(0.0, (int(limit) - usage) / 2**30))
    except (OSError, ValueError):
        pass
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                mems.append(int(line.split()[1]) / 2**20)
                break
    except (OSError, ValueError, IndexError):
        pass
    ram = min(mems) if mems else None
    return {"disk_free_gib": round(disk, 2),
            "ram_available_gib": round(ram, 2) if ram is not None else None,
            "can_boot_workers": disk >= 5 and ram is not None and ram >= 1.5,
            "model_prefetch_reserve_15gib": disk >= 15}

def receipt_state(path):
    data = readjson(path)
    try:
        statv = path.stat() if data is not None else None
    except OSError:
        statv = None
    return {"present": data is not None,
            "status": str(data.get("status", "UNKNOWN"))[:100] if data else "UNKNOWN",
            "age_seconds": round(time.time() - statv.st_mtime, 1)
                           if statv else None}

def audit(mod18):
    p = mod18.native_probe()  # native, exact SHA-pinned, read-only
    p["resources_v19"] = reserve()
    p["stop_v19"] = flags()
    p["v18_intent_present"] = (STATE / "nox_v18_oneprint/native_intent.json").exists()
    p["v16_intent_present"] = (STATE / "nox_onemind_v16/native_attempt.json").exists()
    p["v19_intent_present"] = INTENT.exists()
    p["v18_native_receipt"] = receipt_state(
        REPORTS / "NOX_V18_ONEPRINT_NATIVE.json")
    p["v16_native_receipt"] = receipt_state(
        REPORTS / "NOX_ONEMIND_V16_NATIVE.json")
    p["v136_native_receipt"] = receipt_state(
        REPORTS / "NOX_V136_AUTO15_NATIVE_24X7.json")
    p["poller_v4_native_cutover"] = "NOT_ATTESTED"
    p["resource_fairness"] = owner_resource_fairness(mod18)
    p["original_task_and_combank"] = "NOT_ATTESTED_BY_ONEPRINT"
    p["s03_restart_replay"] = "NOT_ATTESTED_BY_ONEPRINT"
    return p


# A throughput goal, not permission to run synthetic load, overheat hardware
# or override an incumbent resource lease. V12.8 already has CPU/GPU caps
# 90/90, stable-IDLE chat yielding and a native per-slot capacity gate.
CPU_TARGET = 90.0
GPU_TARGET = 90.0
FILL_BAND_LOW = 82.0
LATENCY_REGRESSION_LIMIT = 1.35

def resource_fairness(snapshot):
    """Read-only admission advice from the original trusted OwnerPort snapshot.

    This does NOT schedule work or make utilization equal to 90%. Existing
    AUTO15 workers and the GPU Owner remain the sole enforcers.
    """
    base = {"target_cpu_pct": CPU_TARGET, "target_gpu_pct": GPU_TARGET,
            "target_is_not_guaranteed_actual_utilization": True,
            "shared_owner": "INCUMBENT_NATIVE_GPU_OWNER",
            "chat_always_wins": True, "cpu_lane": "HOLD_UNATTESTED",
            "gpu_lane": "HOLD_UNATTESTED", "fair_yield": True,
            "owner_runtime_admission": "NOT_MODIFIED_BY_ONEPRINT"}
    if type(snapshot) is not dict or snapshot.get("schema") != "nox.owner-auto15.v12":
        return base
    mandatory = ("native_attested", "queue_is_incumbent", "owner_cas_healthy",
                 "stop_healthy", "s03_healthy", "combank_healthy")
    if not all(snapshot.get(x) is True for x in mandatory):
        return dict(base, reason="HOLD_OWNER_NOT_ATTESTED")
    if snapshot.get("stop_active") is not False:
        return dict(base, cpu_lane="YIELD_STOP", gpu_lane="YIELD_STOP")
    age = snapshot.get("sample_age_s")
    if type(age) not in (int, float) or not 0 <= age <= 30:
        return dict(base, reason="HOLD_STALE_OWNER_SNAPSHOT")
    keys = ("cpu_pct", "gpu_pct", "ram_headroom_pct", "vram_headroom_pct",
            "free_disk_gib", "chat_p95_ms", "chat_baseline_p95_ms")
    for key in keys:
        v = snapshot.get(key)
        if type(v) not in (int, float) or not 0 <= v < float("inf"):
            return dict(base, reason="HOLD_UNVERIFIED_RESOURCE_" + key)
        if key in ("cpu_pct", "gpu_pct", "ram_headroom_pct",
                   "vram_headroom_pct") and v > 100:
            return dict(base, reason="HOLD_RESOURCE_RANGE_" + key)
    if snapshot["free_disk_gib"] < 5 or snapshot["ram_headroom_pct"] < 10 or \
       snapshot["vram_headroom_pct"] < 10:
        return dict(base, cpu_lane="YIELD_MEMORY_OR_DISK",
                    gpu_lane="YIELD_MEMORY_OR_DISK")
    if snapshot["chat_baseline_p95_ms"] <= 0 or \
       snapshot["chat_p95_ms"] > snapshot["chat_baseline_p95_ms"] * LATENCY_REGRESSION_LIMIT:
        return dict(base, cpu_lane="YIELD_CHAT_LATENCY",
                    gpu_lane="YIELD_CHAT_LATENCY")
    pulses = snapshot.get("chat_idle_stable_pulses")
    if snapshot.get("chat_state") != "IDLE" or type(pulses) is not int or pulses < 3:
        return dict(base, cpu_lane="YIELD_ACTIVE_CHAT",
                    gpu_lane="YIELD_ACTIVE_CHAT")
    def lane(load, goal):
        if load >= goal:
            return "YIELD_AT_90_CAP"
        if load >= FILL_BAND_LOW:
            return "SOFT_BACKOFF_FAIR_SHARE"
        return "ALLOW_INCUMBENT_READY_TASK_BACKFILL"
    return dict(base, cpu_lane=lane(snapshot["cpu_pct"], CPU_TARGET),
                gpu_lane=lane(snapshot["gpu_pct"], GPU_TARGET),
                observed_cpu_pct=snapshot["cpu_pct"],
                observed_gpu_pct=snapshot["gpu_pct"],
                ready_to_use_existing_owner_only=True)

def owner_resource_fairness(mod18):
    try:
        fleet = mod18.load_fleet()  # exact SHA pinned existing worker API
        if fleet.INFER_CAP_CPU != 90 or fleet.INFER_CAP_GPU != 90:
            return dict(resource_fairness(None),
                        reason="HOLD_INCUMBENT_CAP_DIFFERS_FROM_90")
        port = fleet.valid_owner()
        return resource_fairness(port.read_attested_snapshot())
    except Exception:
        return resource_fairness(None)

def may_boot(p):
    # Unknown historical effect blocks a new *installation*, not monitoring.
    if p["stop_v19"]:
        return "HOLD_STOP"
    if not p["resources_v19"]["can_boot_workers"]:
        return "HOLD_RESOURCES"
    if p["physical_15_verified"]:
        return "ATTACH_EXISTING_15"
    if p["v18_intent_present"]:
        return "HOLD_V18_PRIOR_EFFECT_RECONCILE"
    if p["v19_intent_present"]:
        return "HOLD_V19_PRIOR_EFFECT_RECONCILE"
    if not p["supervisor"]:
        return "HOLD_SUPERVISOR_NOT_AVAILABLE"
    return "ELIGIBLE_ONE_NATIVE_INSTALL"

def call_auto(timeout=220):
    try:
        p = subprocess.run([sys.executable, "-I", "-B", str(CHECKOUT / AUTO),
                            "--install"], capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL,
                           check=False)
        return {"rc": p.returncode,
                "stdout_sha256": digest(p.stdout.encode()),
                "stderr_sha256": digest(p.stderr.encode())}
    except (OSError, subprocess.TimeoutExpired):
        return {"rc": 75, "status": "HOLD_POSSIBLE_NATIVE_EFFECT"}

def stage_c08(mod16):
    # Deterministic, narrow actual Python source generation and execution;
    # candidate is never loaded into the live brain or COMBANK.
    reg = json.loads(regular(CHECKOUT / REG))
    values, ops = mod16.registry_index(reg)
    candidate = mod16.code_candidate((values, ops))
    sha = digest(candidate)
    path = STAGE / ("c08_abi_" + sha[:16] + ".py")
    if path.exists():
        if regular(path, 25_000) != candidate:
            raise Hold("HOLD_C08_CANDIDATE_CONFLICT")
    else:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                     getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(candidate)
            f.flush()
            os.fsync(f.fileno())
    proof = mod16.candidate_selftest(candidate, allow_execute=True, path=path)
    if proof.get("execution") != "SOURCE_SELFTEST_PASS":
        raise Hold("HOLD_C08_CANDIDATE_TEST")
    return {"candidate_sha256": sha,
            "candidate_path": str(path),
            "source_selftest": "PASS",
            "semantic_repair": False,
            "independent_judge": False,
            "live_core_deployed": False}

def blockers(p, candidate):
    items = []
    if not p["physical_15_verified"]:
        items.append("AUTO15_NATIVE_PROCESS_PROOF")
    if not p["owner_healthy"]:
        items.append("OWNERPORT_NATIVE_BINDING")
    if p["poller_v4_native_cutover"] != "ATTESTED":
        items.append("POLLER_V4_SAFE_CUTOVER")
    if not candidate or not candidate.get("semantic_repair", False):
        items.append("C08_SEMANTIC_SELF_REPAIR")
    items.extend(("ORIGINAL_TASK_TOOL_EFFECT",
                  "INDEPENDENT_COMBANK_RECEIPT",
                  "S03_RESTART_REPLAY",
                  "CANARY_RELEASE_AND_ROLLBACK",
                  "24H_SOAK"))
    return items

def native(mode):
    source_gate()
    mod18 = trusted_module(V18, "nox19_v18")
    mod16 = trusted_module(V16, "nox19_v16")
    if mode == "audit":
        p = audit(mod18)
        # Read-only audit: prints only symbolic states, no TaskIDs.
        print(json.dumps({"schema": SCHEMA, "status": "READONLY_K1_AUDIT",
                          "observation": p, "blockers": blockers(p, None)},
                         ensure_ascii=False, sort_keys=True))
        return 0
    stage_dir()
    if LOCK.is_symlink():
        raise Hold("HOLD_V19_LOCK_SYMLINK")
    with LOCK.open("a+") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("HOLD_CONCURRENT_ONEPRINT")
        before = audit(mod18)
        decision = may_boot(before)
        effects = []
        if decision == "ELIGIBLE_ONE_NATIVE_INSTALL":
            entry = {"schema": SCHEMA, "status": "POSSIBLE_AUTO15_INSTALL",
                     "boot_id": before.get("boot_id"), "at": utc()}
            fd = os.open(INTENT, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                         getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(asbytes(entry))
                f.flush()
                os.fsync(f.fileno())
            effects.append({"name": "EXISTING_AUTO15_V136",
                            **call_auto()})
        elif decision != "ATTACH_EXISTING_15":
            effects.append({"name": "AUTO15", "status": decision})
        after = audit(mod18)
        candidate = None
        if not after["stop_v19"] and after["resources_v19"]["can_boot_workers"]:
            try:
                candidate = stage_c08(mod16)
            except (Hold, OSError, ValueError, TypeError, KeyError) as err:
                candidate = {"status": "HOLD_C08_" + type(err).__name__}
        errors = blockers(after, candidate)
        status = ("NATIVE_15_PROCESS_ATTESTED_NOT_PRODUCTION_ACCEPTED"
                  if after["physical_15_verified"] else "HOLD_NATIVE_AUTO15_INCOMPLETE")
        report = {"schema": SCHEMA, "observed_at": utc(), "status": status,
                  "boot_decision": decision, "before": before, "after": after,
                  "effects": effects, "candidate": candidate,
                  "blocker_ids": errors, "capability_gates": GATES,
                  "one_queue": True, "one_owner": True,
                  "cpu_target_pct": CPU_TARGET, "gpu_target_pct": GPU_TARGET,
                  "resource_priority": "CHAT_THEN_OWNER_STOP_THEN_FAIR_AUTO15",
                  "fairness_advisory_only": True,
                  "combank_accepted_tasks": "UNVERIFIED",
                  "s03_replay": "UNVERIFIED",
                  "full_semantic_self_build": False,
                  "subjective_consciousness": "NOT_PROVEN",
                  "new_supervisor_daemons": 0, "models_deleted": 0,
                  "training_started": False, "host_rebooted": False}
        atomic(RECEIPT, asbytes(report))
        print(json.dumps({"schema": SCHEMA, "status": status,
                          "auto15_physical": after["physical_15_verified"],
                          "owner_healthy": after["owner_healthy"],
                          "decision": decision,
                          "receipt": str(RECEIPT), "blockers": errors},
                         ensure_ascii=False, sort_keys=True))
        return 0 if after["physical_15_verified"] else 75

def selftest():
    assert len(GATES) == 18
    assert len(set(GATES)) == 18
    assert len(PINS) == 5
    x = {"stop_v19": [], "resources_v19": {"can_boot_workers": True},
         "physical_15_verified": False, "v18_intent_present": False,
         "v19_intent_present": False, "supervisor": True,
         "owner_healthy": False, "poller_v4_native_cutover": "NOT_ATTESTED"}
    assert may_boot(x) == "ELIGIBLE_ONE_NATIVE_INSTALL"
    x["v18_intent_present"] = True
    assert may_boot(x) == "HOLD_V18_PRIOR_EFFECT_RECONCILE"
    x["physical_15_verified"] = True
    assert may_boot(x) == "ATTACH_EXISTING_15"
    x["stop_v19"] = ["STOP"]
    assert may_boot(x) == "HOLD_STOP"
    assert "ORIGINAL_TASK_TOOL_EFFECT" in blockers(x, None)
    return {"schema": SCHEMA, "source_selftest": "PASS",
            "K1": "NOT_PROBED", "physical_workers": "UNKNOWN",
            "independent_task_acceptance": False}

def main(argv=None):
    cli = argparse.ArgumentParser()
    cli.add_argument("mode", choices=("selftest", "audit", "run"))
    mode = cli.parse_args(argv).mode
    if mode == "selftest":
        print(json.dumps(selftest(), sort_keys=True))
        return 0
    try:
        return native(mode)
    except (Hold, OSError, ValueError, TypeError, KeyError) as err:
        reason = str(err) if isinstance(err, Hold) else type(err).__name__
        print(json.dumps({"schema": SCHEMA, "status": "HOLD_FAIL_CLOSED",
                          "reason": reason[:150], "native_full_PASS": False},
                         ensure_ascii=False, sort_keys=True))
        return 75

if __name__ == "__main__":
    raise SystemExit(main())
