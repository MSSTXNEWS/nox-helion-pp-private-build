#!/usr/bin/env python3
"""NOX P1 v12.6.1: one native first-task admission on K1, no new queue.

The owner is the ONLY actor allowed to claim work, start a worker and check
STOP. This program never writes S03/COMBANK, never deploys model code, never
restarts a core service, and NEVER equates a start ACK with acceptance.
It does not run test suites. Unknown native state is a HOLD, not a PASS.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import uuid

ROOT = Path("/workspace/nox")
STATE = ROOT / "state"
REPORTS = ROOT / "control_reports"
OWNER_FILE = ROOT / "ops/nox_native_owner_port_v12.py"
BINDING = STATE / "nox_owner_auto15_binding.json"
REPORT = REPORTS / "nox_p1_first_native_v12_6_1.json"
MARK = STATE / "nox_p1_first_native_v12_6_1_attempt.json"
LOCK = STATE / "nox_p1_first_native_v12_6_1.lock"
SCHEMA = "nox.first-native-task.v12.6.1"
OWNER_SCHEMA = "nox.owner-auto15.v12"


class Hold(Exception):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def regular(path, limit, trusted=False):
    if path.is_symlink():
        raise Hold("HOLD_SYMLINK_" + path.name)
    fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise Hold("HOLD_FILE_KIND_OR_SIZE_" + path.name)
        if trusted and (info.st_mode & 0o022):
            raise Hold("HOLD_OWNER_FILE_WRITABLE_BY_OTHERS")
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise Hold("HOLD_OVERSIZED_" + path.name)
    return data


def write_json(path, value):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd, temp = tempfile.mkstemp(prefix=".nox-p1-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def first_owner():
    raw = regular(BINDING, 32768, trusted=True)
    try:
        b = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise Hold("HOLD_OWNER_BINDING_INVALID")
    if type(b) is not dict or b.get("approved") is not True:
        raise Hold("HOLD_OWNER_NOT_APPROVED")
    if b.get("schema") != "nox.owner-auto15-binding.v12":
        raise Hold("HOLD_OWNER_BINDING_SCHEMA")
    if not re.fullmatch(r"[a-f0-9]{7,40}", str(b.get("source_commit", ""))):
        raise Hold("HOLD_OWNER_SOURCE_COMMIT")
    data = regular(OWNER_FILE, 1048576, trusted=True)
    if b.get("owner_port_sha256") != hashlib.sha256(data).hexdigest():
        raise Hold("HOLD_OWNER_SOURCE_SHA")
    spec = importlib.util.spec_from_file_location("nox_p1_trusted_owner", str(OWNER_FILE))
    if spec is None or spec.loader is None:
        raise Hold("HOLD_OWNER_IMPORT_SPEC")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    maker = getattr(module, "create_owner_port", None)
    if not callable(maker):
        raise Hold("HOLD_OWNER_FACTORY_MISSING")
    port = maker()
    for method in ("read_attested_snapshot", "claim_and_start_exact"):
        if not callable(getattr(port, method, None)):
            raise Hold("HOLD_OWNER_METHOD_" + method)
    return port


def positive_int(x):
    return type(x) is int and x > 0


def finite_number(x, low=0.0, high=None):
    return type(x) in (float, int) and math.isfinite(x) and x >= low and (
        high is None or x <= high)


def admitted(snapshot):
    if type(snapshot) is not dict or snapshot.get("schema") != OWNER_SCHEMA:
        raise Hold("HOLD_OWNER_SNAPSHOT_SCHEMA")
    for key in ("native_attested", "queue_is_incumbent", "owner_cas_healthy",
                "stop_healthy", "s03_healthy", "combank_healthy"):
        if snapshot.get(key) is not True:
            raise Hold("HOLD_OWNER_GATE_" + key)
    if snapshot.get("stop_active") is not False:
        raise Hold("HOLD_STOP_ACTIVE_OR_UNKNOWN")
    if not positive_int(snapshot.get("owner_epoch")):
        raise Hold("HOLD_OWNER_EPOCH")
    if not positive_int(snapshot.get("queue_revision")):
        raise Hold("HOLD_QUEUE_REVISION")
    if not finite_number(snapshot.get("sample_age_s"), 0, 30):
        raise Hold("HOLD_STALE_OWNER_SNAPSHOT")
    for key in ("ram_headroom_pct", "vram_headroom_pct", "cpu_pct", "gpu_pct"):
        if not finite_number(snapshot.get(key), 0, 100):
            raise Hold("HOLD_INVALID_RESOURCE_" + key)
    for key in ("free_disk_gib", "chat_p95_ms", "chat_baseline_p95_ms"):
        if not finite_number(snapshot.get(key), 0):
            raise Hold("HOLD_INVALID_METRIC_" + key)
    if snapshot["chat_baseline_p95_ms"] <= 0:
        raise Hold("HOLD_CHAT_BASELINE")
    if snapshot["chat_state"] != "IDLE" or type(snapshot.get("chat_idle_stable_pulses")) is not int or snapshot["chat_idle_stable_pulses"] < 3:
        raise Hold("HOLD_CHAT_NOT_IDLE")
    if snapshot["chat_p95_ms"] > snapshot["chat_baseline_p95_ms"] * 1.35:
        raise Hold("HOLD_CHAT_SLOW")
    if snapshot["free_disk_gib"] < 5 or snapshot["ram_headroom_pct"] < 10:
        raise Hold("HOLD_DISK_OR_RAM_RESERVE")
    if snapshot["cpu_pct"] >= 90 or snapshot["gpu_pct"] >= 90:
        raise Hold("HOLD_COMPUTE_CAPACITY")
    leases = snapshot.get("active_leases")
    if type(leases) is not list:
        raise Hold("HOLD_ACTIVE_LEASES_UNKNOWN")
    if len(leases) != 0:
        raise Hold("HOLD_FIRST_TASK_REQUIRES_FREE_NATIVE_SLOT")
    return "AUTO-01"


def verify_ack(ack, snapshot, slot):
    if type(ack) is not dict or ack.get("native_started") is not True:
        return None
    if ack.get("slot_id") != slot:
        return None
    if not isinstance(ack.get("task_id"), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", ack["task_id"]):
        return None
    for key in ("revision", "fence", "stop_epoch"):
        if not positive_int(ack.get(key)):
            return None
    if ack.get("owner_epoch") != snapshot["owner_epoch"]:
        return None
    for key in ("cas_admitted", "stop_checked", "taskpacket_validated",
                "inference_permit_bound", "resource_budget_enforced"):
        if ack.get(key) is not True:
            return None
    if ack.get("resource_budget_ack") != {"cpu_pct": 90.0, "gpu_pct": 90.0}:
        return None
    return {key: ack.get(key) for key in (
        "slot_id", "task_id", "revision", "fence", "stop_epoch",
        "owner_epoch", "run_id", "attempt_id", "lease_id", "worker_pid")}


def once():
    if ROOT.is_symlink() or STATE.is_symlink() or REPORTS.is_symlink():
        raise Hold("HOLD_UNTRUSTED_NOX_ROOT")
    if not (ROOT / "control_repo/.git").is_dir():
        raise Hold("HOLD_NOT_K1_CHECKOUT")
    if not STATE.is_dir() or not REPORTS.is_dir():
        raise Hold("HOLD_MISSING_NATIVE_DIR")
    if LOCK.is_symlink():
        raise Hold("HOLD_LOCK_SYMLINK")
    with LOCK.open("a+") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("HOLD_ANOTHER_P1_ATTEMPT")
        if MARK.exists():
            try:
                previous = json.loads(regular(MARK, 16384))
            except (OSError, ValueError, UnicodeDecodeError, Hold):
                raise Hold("HOLD_PREVIOUS_ATTEMPT_UNREADABLE")
            if previous.get("state") in ("POSSIBLE_EFFECT", "START_ACK"):
                raise Hold("HOLD_PREVIOUS_NATIVE_EFFECT_REQUIRES_READBACK")
        port = first_owner()
        snapshot = port.read_attested_snapshot()
        slot = admitted(snapshot)
        nonce = uuid.uuid4().hex
        request = {
            "schema": SCHEMA, "state": "POSSIBLE_EFFECT",
            "attempt_ref": nonce, "requested_at": now(),
            "owner_epoch": snapshot["owner_epoch"],
            "queue_revision": snapshot["queue_revision"], "slot": slot
        }
        # The marker is durable BEFORE the native claim; a lost ACK is not retried.
        write_json(MARK, request)
        resource_class = ("TINY_CPU_ONLY" if
                          snapshot["free_disk_gib"] < 15 or
                          snapshot["vram_headroom_pct"] < 10 else "OWNER_GATED")
        ack = port.claim_and_start_exact(
            slot_id=slot,
            expected_queue_revision=snapshot["queue_revision"],
            owner_epoch=snapshot["owner_epoch"],
            max_cpu_pct=90.0,
            max_gpu_pct=90.0,
            resource_class=resource_class)
        if ack is None:
            request["state"] = "NO_NATIVE_TASK_GRANTED"
            write_json(MARK, request)
            return {"status": "HOLD_NO_READY_AUTHORIZED_TASK",
                    "owner_epoch": snapshot["owner_epoch"],
                    "attempt_ref": nonce}
        granted = verify_ack(ack, snapshot, slot)
        if granted is None:
            return {"status": "HOLD_START_ACK_UNVERIFIED",
                    "owner_epoch": snapshot["owner_epoch"],
                    "attempt_ref": nonce,
                    "effect_might_have_occurred": True}
        request.update(state="START_ACK", native=granted)
        write_json(MARK, request)
        return {"status": "NATIVE_START_ACK_ACCEPTANCE_PENDING",
                "native": granted, "attempt_ref": nonce,
                "combank_accepted": "NOT_ATTESTED",
                "independent_review": "NOT_ATTESTED"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", required=True)
    parser.parse_args()
    output = {"schema": SCHEMA, "observed_at": now(),
              "phase": "ONE_REAL_NATIVE_CLAIM_ONLY",
              "tests_executed": 0, "models_downloaded": 0,
              "restarts": 0, "host_reboots": 0,
              "combank_accepted": "NOT_ATTESTED"}
    try:
        output.update(once())
    except Hold as exc:
        output.update(status="HOLD", reason=str(exc))
    except Exception as exc:
        output.update(status="HOLD_UNKNOWN_EFFECT",
                      reason="UNEXPECTED_" + type(exc).__name__)
    try:
        write_json(REPORT, output)
    except Exception:
        pass
    print(json.dumps(output, sort_keys=True, ensure_ascii=False))
    if output["status"] != "NATIVE_START_ACK_ACCEPTANCE_PENDING":
        raise SystemExit(75)


if __name__ == "__main__":
    main()
