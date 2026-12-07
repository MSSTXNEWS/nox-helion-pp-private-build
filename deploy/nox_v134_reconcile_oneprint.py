#!/usr/bin/env python3
"""NOX HELION v13.4 one-print continuation for incumbent K1 control poller.

No second scheduler/owner/queue. This command reconciles existing receipts.
It may invoke the EXISTING guarded slot97660 exactly once when no earlier
attempt is observable; it may invoke the EXISTING v13.3 exact-duplicate cleaner
after its native v12.12/owner gates. Unknown effects are never replayed.
No OS reboot, blanket model deletion, S03/queue edits, secret export or fake PASS.
"""
from __future__ import annotations

import argparse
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

ROOT = Path("/workspace/nox")
CHECKOUT = ROOT / "control_repo"
STATE = ROOT / "state"
REPORTS = ROOT / "control_reports"
OUTPUT = REPORTS / "NOX_V134_ONEPRINT_RECONCILE.json"
LOCK = STATE / "nox_v134_oneprint.lock"
RESTART_INTENT = STATE / "nox_v134_oneprint_restart_intent.json"
SCHEMA = "nox.native.oneprint.reconcile.v13.4"
STOP = ("STOP", "STOP_ALL", "stop.active", "stop_global", "NOX_STOP",
        "owner_stop.active")
CORE = ("nox_autonomic_a_v12", "nox_autonomic_b_v12",
        "nox_autonomic_c_v12", "nox_selfmodel_v1", "nox_metacognition_v12")
PINNED = {
    "deploy/nox_megafinish_v13_4.py": "ff7dfc7768886f61ddfdf0f6f5fee3a5f5b8d0c0",
    "deploy/nox_k1_megapatch_auto15_v13_3.py": "cfb7ff4766248fb5c5818f9c069adac148e2f68c",
    "deploy/nox_auto15_native_megafleet_v12_8.py": "313f798177fdb3c98781ccf0f1487635f52f4282",
    "deploy/nox_megarelease_v12_12.py": "3ca458f2fd71d531863b0f641957b17be97a9616",
    "deploy/nox_global_cleanup_v13_3.py": "5b4cbba7209991dcb756770f1feabf1e2745472e",
    "deploy/nox_dl100_exact_clean.py": "44dd46da17a1d1c35f4a27f04a9b978332d4bcb1",
    "deploy/nox_supercode_v12_contract.json": "d8c0dce6d8be7173b8767b00b2b96c66a392f725",
    "deploy/model_map.json": "f45b6bed31d3008762f4539ae68acc06b62f465f",
}
RECEIPTS = (
    "NOX_V1212_PREPARE.json", "NOX_V1212_DOWNLOAD.json",
    "NOX_V1212_BOOT.json", "NOX_V1212_SMOKE.json",
    "NOX_V1212_RETIRE.json", "NOX_V1212_FINAL.json",
    "NOX_AUTO15_MEGA_V13_3.json", "NOX_MEGAFINISH_V13_4.json",
    "NOX_V134_MEGAPRINT_READBACK.json", "NOX_V13_3_GLOBAL_CLEAN.json",
)
MAX_READ = 3_600_000


class Hold(Exception):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(path, cap=MAX_READ):
    if path.is_symlink() or not path.is_file():
        raise Hold("HOLD_NOT_REGULAR:" + path.name)
    fd = os.open(str(path), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, "rb") as stream:
        s = os.fstat(stream.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size > cap:
            raise Hold("HOLD_FILE_KIND_OR_SIZE:" + path.name)
        raw = stream.read(cap + 1)
    if len(raw) > cap:
        raise Hold("HOLD_FILE_OVERSIZED:" + path.name)
    return raw


def jsonfile(path, cap=MAX_READ):
    value = json.loads(regular(path, cap))
    if type(value) is not dict:
        raise Hold("HOLD_JSON_NOT_OBJECT:" + path.name)
    return value


def atomic(path, value):
    if path.is_symlink() or path.parent.is_symlink() or not path.parent.is_dir():
        raise Hold("HOLD_REPORT_DIRECTORY")
    fd, temporary = tempfile.mkstemp(prefix=".nox134-oneprint-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False, sort_keys=True, allow_nan=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def check_root():
    for path in (ROOT, CHECKOUT, STATE, REPORTS):
        if path.is_symlink() or not path.is_dir():
            raise Hold("HOLD_K1_NATIVE_DIRECTORY:" + path.name)
    if not (CHECKOUT / ".git").is_dir():
        raise Hold("HOLD_K1_GIT_CHECKOUT")


def source_pins():
    pins = {}
    for rel, expected in PINNED.items():
        local = CHECKOUT / rel
        regular(local)
        try:
            head = subprocess.run(
                ["git", "-C", str(CHECKOUT), "rev-parse", "--verify", "HEAD:" + rel],
                capture_output=True, text=True, timeout=12, check=False,
                stdin=subprocess.DEVNULL,
            )
            work = subprocess.run(
                ["git", "-C", str(CHECKOUT), "hash-object", "--no-filters", str(local)],
                capture_output=True, text=True, timeout=12, check=False,
                stdin=subprocess.DEVNULL,
            )
        except (OSError, subprocess.TimeoutExpired):
            raise Hold("HOLD_GIT_EXECUTION:" + rel)
        if head.returncode or work.returncode:
            raise Hold("HOLD_GIT_READ:" + rel)
        if head.stdout.strip() != expected or work.stdout.strip() != expected:
            raise Hold("HOLD_SOURCE_SHA_DRIFT:" + rel)
        pins[rel] = expected
    return pins


def stop_names():
    return [name for name in STOP if (STATE / name).exists()
            or (STATE / name).is_symlink()]


def resource_snapshot():
    result = {}
    disk = os.statvfs(str(ROOT))
    result["disk_free_gib"] = round(disk.f_bavail * disk.f_frsize / 2**30, 2)
    result["disk_total_gib"] = round(disk.f_blocks * disk.f_frsize / 2**30, 2)
    reserves = []
    m = Path("/sys/fs/cgroup")
    try:
        limit = (m / "memory.max").read_text().strip()
        if limit.isdigit():
            used = int((m / "memory.current").read_text().strip())
            reserves.append(max(0, (int(limit) - used) / 2**30))
    except (OSError, ValueError):
        pass
    try:
        row = next(x for x in Path("/proc/meminfo").read_text().splitlines()
                   if x.startswith("MemAvailable:"))
        reserves.append(int(row.split()[1]) / 2**20)
    except (OSError, ValueError, StopIteration, IndexError):
        pass
    result["ram_available_gib"] = round(min(reserves), 2) if reserves else None
    return result


def supervisor():
    try:
        p = subprocess.run(["supervisorctl", "status"], capture_output=True,
                           text=True, timeout=12, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return {"state": "HOLD_UNAVAILABLE", "core": {}, "states": {}}
    if p.returncode:
        return {"state": "HOLD_EXIT", "core": {}, "states": {}}
    statuses = {}
    for line in p.stdout[:150_000].splitlines():
        terms = line.split()
        if len(terms) >= 2:
            statuses[terms[0]] = terms[1]
    core = {name: statuses.get(name, "ABSENT") for name in CORE}
    counts = {name: sum(s == name for s in statuses.values())
              for name in ("RUNNING", "FATAL", "STOPPED", "BACKOFF", "STARTING")}
    return {"state": "OBSERVED", "core": core, "states": counts,
            "all_five_core_running": all(x == "RUNNING" for x in core.values())}


def receipts():
    out = {}
    for name in RECEIPTS:
        path = REPORTS / name
        if not path.exists() and not path.is_symlink():
            out[name] = {"state": "MISSING_NOT_PROOF_OF_NO_EFFECT"}
            continue
        try:
            data = jsonfile(path)
            age = round(time.time() - path.stat().st_mtime, 1)
            out[name] = {"state": "OBSERVED", "schema": str(data.get("schema", ""))[:100],
                         "status": str(data.get("status", "UNKNOWN"))[:130],
                         "age_seconds": age, "sha256": digest(regular(path))}
            for field in ("worker_pids_verified", "system_restarted",
                          "deleted_files", "deleted_bytes", "native_task_ids_accepted"):
                if field in data and type(data[field]) in (bool, int, float):
                    out[name][field] = data[field]
        except (OSError, ValueError, TypeError, Hold):
            out[name] = {"state": "HOLD_UNTRUSTED_OR_UNREADABLE"}
    return out


def poller():
    snap = {"state": "UNKNOWN"}
    try:
        h = regular(STATE / "poller.hb", 64).decode("ascii").strip()
        age = time.time() - int(h)
        snap = {"state": "HEARTBEAT_OBSERVED", "age_seconds": round(age, 1)}
    except (OSError, ValueError, UnicodeError, Hold):
        pass
    try:
        hashes = jsonfile(STATE / "control_hashes.json", 250_000)
        snap["cursor_97659"] = "slot97659.cmd" in hashes
        snap["cursor_97660"] = "slot97660.cmd" in hashes
        snap["cursor_97661"] = "slot97661.cmd" in hashes
        snap["cursor_entries"] = len(hashes)
    except (OSError, ValueError, TypeError, Hold):
        snap["cursor"] = "UNAVAILABLE"
    return snap


def live_selfwork():
    path = ROOT / "razum/selfwork.py"
    source = CHECKOUT / "deploy/razum/selfwork.py"
    try:
        a, b = regular(path, 3_000_000), regular(source, 3_000_000)
        return {"state": "HASH_OBSERVED", "same_bytes": digest(a) == digest(b),
                "live_sha256": digest(a), "source_sha256": digest(b)}
    except (OSError, Hold):
        return {"state": "NOT_ATTESTED"}


def run_existing(argv, max_seconds):
    begun = time.monotonic()
    p = None
    try:
        p = subprocess.Popen(argv, cwd=str(ROOT), start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
        output, _ = p.communicate(timeout=max_seconds)
        return {"exit_code": p.returncode,
                "duration_seconds": round(time.monotonic() - begun, 1),
                "stdout_sha256": digest(output), "stdout_bytes": len(output)}
    except subprocess.TimeoutExpired:
        if p is not None:
            try:
                os.killpg(p.pid, signal.SIGKILL)
                p.communicate(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass
        return {"exit_code": 124, "reason": "HOLD_EXECUTOR_TIMEOUT_POSSIBLE_EFFECT"}
    except OSError:
        return {"exit_code": 125, "reason": "HOLD_EXECUTOR_UNAVAILABLE"}


def restart_reasons(recs, pol, stops, sup, resources):
    reasons = []
    # An absent receipt does NOT prove that an old attempt had no effect.
    for name in ("NOX_AUTO15_MEGA_V13_3.json", "NOX_MEGAFINISH_V13_4.json"):
        if recs[name]["state"] != "MISSING_NOT_PROOF_OF_NO_EFFECT":
            reasons.append("PREVIOUS_EFFECT_EXISTS_OR_UNTRUSTED:" + name)
    for n in ("slot97659.txt", "slot97660.txt"):
        if (REPORTS / n).exists() or (REPORTS / n).is_symlink():
            reasons.append("PREVIOUS_SLOT_LOG:" + n)
    if pol.get("cursor_97659") is not False or pol.get("cursor_97660") is not False:
        reasons.append("PREVIOUS_SLOT_CURSOR_UNKNOWN_OR_ATTEMPTED")
    if RESTART_INTENT.exists() or RESTART_INTENT.is_symlink():
        reasons.append("RESTART_INTENT_ALREADY_EXISTS")
    if stops:
        reasons.append("STOP_OR_UNKNOWN")
    if not sup.get("all_five_core_running", False):
        reasons.append("CORE_NOT_IDLE_RESTART_READY")
    if resources["disk_free_gib"] < 5 or resources["ram_available_gib"] is None or resources["ram_available_gib"] < 1.5:
        reasons.append("RESOURCE_PREFLIGHT_HOLD")
    binding = STATE / "nox_owner_auto15_binding.json"
    try:
        b = jsonfile(binding, 128_000)
        if b.get("schema") != "nox.owner-auto15-binding.v12" or b.get("approved") is not True:
            reasons.append("OWNER_NOT_APPROVED")
    except (OSError, Hold, ValueError, TypeError):
        reasons.append("OWNER_BINDING_NOT_ATTESTED")
    return reasons


def cleanup(recs, stops, actions):
    # Existing v12.12 strict retire owns excluded legacy models. Reuse ONLY
    # the existing v13.3 duplicate/bytecode cleaner. Never bulk-delete weights.
    if stops:
        actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_STOP"})
        return
    if os.geteuid() != 0:
        actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_ROOT_REQUIRED"})
        return
    record = recs["NOX_V13_3_GLOBAL_CLEAN.json"]
    state = record["state"]
    if state == "HOLD_UNTRUSTED_OR_UNREADABLE":
        actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_PRIOR_UNKNOWN_EFFECT"})
        return
    if state == "OBSERVED":
        existing = jsonfile(REPORTS / "NOX_V13_3_GLOBAL_CLEAN.json")
        if existing.get("mode") != "PLAN" or existing.get("status") != "PLANNED_NOT_EXECUTED":
            actions.append({"operation": "EXACT_DUPLICATES", "state": "NO_BLIND_REPLAY",
                            "previous_status": str(existing.get("status", "UNKNOWN"))[:90]})
            return
        if not 0 <= time.time() - (REPORTS / "NOX_V13_3_GLOBAL_CLEAN.json").stat().st_mtime < 3 * 3600:
            actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_STALE_PLAN_NO_AUTO_REPLAN"})
            return
    else:
        plan = run_existing([sys.executable, "-I", "-B",
                             str(CHECKOUT / "deploy/nox_global_cleanup_v13_3.py"), "--plan"], 170)
        actions.append({"operation": "EXACT_DUPLICATES_PLAN", **plan})
        if plan["exit_code"] != 0:
            return
        try:
            planned = jsonfile(REPORTS / "NOX_V13_3_GLOBAL_CLEAN.json")
            if planned.get("mode") != "PLAN" or planned.get("status") != "PLANNED_NOT_EXECUTED":
                actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_PLAN_RECEIPT"})
                return
        except (OSError, Hold, ValueError, TypeError):
            actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_PLAN_READBACK"})
            return
    # The incumbent cleaner checks full v12.12 FINAL, owner binding, SHA,
    # open files, STOP and immutable duplicates before each irreversible unlink.
    final = recs["NOX_V1212_FINAL.json"]
    if final.get("status") != "CORE_RESTARTED_AND_CHAT_INFERRED_NOT_FULL_AUTONOMY":
        actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_NO_V1212_FINAL"})
        return
    if final.get("age_seconds", 1e99) > 3 * 3600:
        actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_STALE_FINAL"})
        return
    intent = STATE / "nox_v134_oneprint_clean_intent.json"
    if intent.exists() or intent.is_symlink():
        actions.append({"operation": "EXACT_DUPLICATES", "state": "HOLD_PRIOR_CLEANUP_INTENT"})
        return
    atomic(intent, {"schema": SCHEMA, "observed_at": now(),
                    "effect": "CALL_EXISTING_V13_3_EXACT_CLEANER", "status": "UNKNOWN_UNTIL_READBACK"})
    result = run_existing([sys.executable, "-I", "-B",
                           str(CHECKOUT / "deploy/nox_global_cleanup_v13_3.py"), "--apply"], 500)
    actions.append({"operation": "EXACT_DUPLICATES_APPLY", **result})
    try:
        proof = jsonfile(REPORTS / "NOX_V13_3_GLOBAL_CLEAN.json")
        actions.append({"operation": "EXACT_DUPLICATES_READBACK",
                        "state": str(proof.get("status", "UNKNOWN"))[:100],
                        "deleted_files": proof.get("deleted_files", "UNKNOWN"),
                        "deleted_bytes": proof.get("deleted_bytes", "UNKNOWN")})
    except (OSError, Hold, ValueError, TypeError):
        actions.append({"operation": "EXACT_DUPLICATES_READBACK", "state": "UNKNOWN_PARTIAL_EFFECT"})


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--audit", action="store_true")
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        example = {name: {"state": "MISSING_NOT_PROOF_OF_NO_EFFECT"} for name in RECEIPTS}
        sup = {"all_five_core_running": True}
        res = {"disk_free_gib": 25, "ram_available_gib": 5}
        reasons = restart_reasons(example, {"cursor_97659": False, "cursor_97660": False}, [], sup, res)
        assert "OWNER_BINDING_NOT_ATTESTED" in reasons
        reasons = restart_reasons(example, {"cursor_97659": True, "cursor_97660": False}, [], sup, res)
        assert "PREVIOUS_SLOT_CURSOR_UNKNOWN_OR_ATTEMPTED" in reasons
        reasons = restart_reasons(example, {"cursor_97659": False, "cursor_97660": False}, ["STOP"], sup, res)
        assert "STOP_OR_UNKNOWN" in reasons
        assert len(PINNED) == 8 and len(RECEIPTS) == 10
        print(json.dumps({"schema": SCHEMA, "selftest": "PASS_PURE_GATES",
                          "checks": 4, "K1": "NOT_PROBED"}))
        return 0
    check_root()
    if LOCK.is_symlink():
        raise Hold("HOLD_ONEPRINT_LOCK_SYMLINK")
    with LOCK.open("a+") as fp:
        try:
            fcntl.flock(fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Hold("HOLD_PARALLEL_ONEPRINT")
        result = {"schema": SCHEMA, "observed_at": now(),
                  "mode": "APPLY" if args.apply else "AUDIT", "status": "HOLD",
                  "host_rebooted": False, "new_owner": False,
                  "new_queue": False, "s03_modified": False,
                  "full_autonomy_accepted": False, "native_combank_accepted": False,
                  "actions": []}
        try:
            result["pins"] = source_pins()
            result["stop"] = stop_names()
            result["resources"] = resource_snapshot()
            result["supervisor"] = supervisor()
            result["poller"] = poller()
            result["selfwork"] = live_selfwork()
            result["native_receipts_before"] = receipts()
            if args.apply:
                reasons = restart_reasons(result["native_receipts_before"],
                                          result["poller"], result["stop"],
                                          result["supervisor"], result["resources"])
                if reasons:
                    result["actions"].append({"operation": "EXISTING_V134_RESTART",
                                              "state": "HOLD_NO_REPLAY", "reasons": reasons})
                else:
                    atomic(RESTART_INTENT, {"schema": SCHEMA, "observed_at": now(),
                                           "status": "UNKNOWN_UNTIL_NATIVE_READBACK",
                                           "executor": "control/slot97660.cmd"})
                    attempt = run_existing(["bash", str(CHECKOUT / "control/slot97660.cmd")], 810)
                    result["actions"].append({"operation": "EXISTING_V134_RESTART",
                                              "state": "ATTEMPTED_UNKNOWN_UNTIL_READBACK",
                                              **attempt})
                # Never mix cleanup with a just-attempted restart. Time-bound poller.
                attempted_restart = any(a["operation"] == "EXISTING_V134_RESTART"
                                        and a["state"] == "ATTEMPTED_UNKNOWN_UNTIL_READBACK"
                                        for a in result["actions"])
                if not attempted_restart:
                    cleanup(result["native_receipts_before"], result["stop"], result["actions"])
            result["native_receipts_after"] = receipts()
            result["status"] = "RECONCILED_PARTIAL_NOT_FULL_AUTONOMY"
        except (Hold, OSError, TypeError, ValueError, subprocess.TimeoutExpired) as exc:
            result["status"] = "HOLD"
            result["reason"] = str(exc) if isinstance(exc, Hold) else type(exc).__name__
        result["completed_at"] = now()
        atomic(OUTPUT, result)
        print(json.dumps({"schema": SCHEMA, "mode": result["mode"],
                          "status": result["status"],
                          "actions": result["actions"],
                          "report": str(OUTPUT),
                          "full_autonomy_accepted": False},
                         ensure_ascii=False, sort_keys=True))
        return 0 if result["status"].startswith("RECONCILED_") else 75


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Hold, OSError, ValueError, TypeError) as error:
        print(json.dumps({"schema": SCHEMA, "status": "HOLD",
                          "reason": str(error) if isinstance(error, Hold)
                          else type(error).__name__}, ensure_ascii=False))
        sys.exit(75)
