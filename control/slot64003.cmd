set -eu
umask 077
python3 -I -B - <<'PY'
import base64
import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile

OPERATION = "e4d680e1dd7c4623bd24d63f4459ccb9"
REQUEST_SHA256 = "ff07b94f33a631ba1a7611336fd726b1da9fa1f71875330801fafd161d14fbc9"
EXPIRES = datetime.datetime.fromisoformat("2026-12-08T20:08:45+00:00")
REQUEST_FILE = "NOX_K1_ONEPRINT_" + OPERATION + ".json"
RECEIPT_FILE = "NOX_K1_ONEPRINT_" + OPERATION + ".receipt.json"
MAX_REQUEST_BYTES = 262144
ROOT = Path("/workspace/nox")
BOOT = Path("/proc/sys/kernel/random/boot_id")
TARGET = ROOT / "ops/oneprint-selfwrite-v2"
ENTRYPOINT = TARGET / "deploy/nox_k1_oneprint_v27.py"


class Hold(Exception):
    pass


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def run(args, timeout, data=None):
    stream = {"stdin": subprocess.DEVNULL} if data is None else {"input": data}
    return subprocess.run(args, **stream, capture_output=True, timeout=timeout, check=False)


def matches(data, digest):
    return isinstance(digest, str) and hmac.compare_digest(hashlib.sha256(data).hexdigest(), digest)


def check_expiry():
    if now() >= EXPIRES:
        raise Hold("REQUEST_EXPIRED")


def private_packet():
    listed = run(["rclone", "listremotes", "--long"], 5)
    if listed.returncode:
        raise Hold("PRIVATE_DRIVE_UNAVAILABLE")
    remotes = []
    for line in listed.stdout.decode("utf-8", "replace").splitlines():
        columns = line.split()
        if len(columns) == 2 and columns[1] == "drive" and re.fullmatch(r"[A-Za-z0-9_-]+:", columns[0]):
            remotes.append(columns[0])
    for remote in remotes[:6]:
        for folder in ("NOX-Reports/", ""):
            check_expiry()
            prefix = remote + folder
            try:
                fetched = run([
                    "rclone", "cat", prefix + REQUEST_FILE, "--head", str(MAX_REQUEST_BYTES + 1),
                    "--retries", "1", "--low-level-retries", "1",
                ], 12)
            except subprocess.SubprocessError:
                continue
            data = fetched.stdout
            if fetched.returncode == 0 and 0 < len(data) <= MAX_REQUEST_BYTES and matches(data, REQUEST_SHA256):
                return prefix, json.loads(data)
    raise Hold("PRIVATE_PACKET_UNAVAILABLE")


def packet_parts(packet):
    if (packet.get("schema") != "nox.k1.oneprint-stage-request.v1"
            or packet.get("operation_id") != OPERATION
            or packet.get("expires_utc") != EXPIRES.isoformat()
            or packet.get("hostname") != socket.gethostname()
            or type(packet.get("instance")) is not int):
        raise Hold("PACKET_IDENTITY_MISMATCH")
    instance = os.environ.get("CONTAINER_ID", "")
    if instance.isdecimal() and int(instance) != packet["instance"]:
        raise Hold("PROVIDER_INSTANCE_MISMATCH")
    if os.geteuid() != 0 or not ROOT.is_dir():
        raise Hold("K1_OWNER_CONTEXT_REQUIRED")
    loader = base64.b64decode(packet["loader_b64"], validate=True)
    patch = base64.b64decode(packet["patch_b64"], validate=True)
    if (not matches(loader, packet.get("loader_sha256"))
            or not matches(patch, packet.get("patch_sha256"))):
        raise Hold("RELEASE_SHA_MISMATCH")
    return loader, patch


def json_result(output):
    try:
        value = json.loads(output)
    except (ValueError, UnicodeError):
        return {}
    return value if isinstance(value, dict) else {}


def stage_and_observe(packet, proof):
    loader, patch = packet_parts(packet)
    check_expiry()
    boot_id = BOOT.read_text(encoding="ascii").strip()
    proof["host_sha256"] = hashlib.sha256(socket.gethostname().encode("ascii")).hexdigest()
    proof["boot_sha256"] = hashlib.sha256(boot_id.encode("ascii")).hexdigest()
    proof["slot"] = 64003
    staged = run([
        sys.executable, "-I", "-B", "-c", loader.decode("utf-8"),
        "owner-loader", packet["patch_sha256"], packet["hostname"],
    ], 145, patch)
    proof["stage_exit"] = staged.returncode
    stage = json_result(staged.stdout if staged.returncode == 0 else staged.stderr)
    proof["stage"] = stage
    if (staged.returncode or stage.get("status") not in {"STAGED", "ALREADY_STAGED"}
            or stage.get("worktree") != str(TARGET)
            or stage.get("patch_sha256") != packet["patch_sha256"]
            or not re.fullmatch(r"[0-9a-f]{40}", str(stage.get("source_commit", "")))):
        raise Hold("STAGE_REQUIRES_NATIVE_RECONCILIATION")
    if BOOT.read_text(encoding="ascii").strip() != boot_id:
        raise Hold("K1_BOOT_CHANGED_AFTER_STAGE")
    observed = run([
        sys.executable, "-I", "-B", str(ENTRYPOINT), "selfwrite-preflight",
        "--private-first-worktree", "--host", packet["hostname"], "--boot-id", boot_id,
        "--source-commit", stage["source_commit"],
    ], 75)
    proof["preflight_exit"] = observed.returncode
    proof["preflight"] = json_result(observed.stdout)
    if observed.returncode or proof["preflight"].get("status") != "SELFWORK_PREFLIGHT_OBSERVED":
        raise Hold("SELFWORK_PREFLIGHT_REQUIRES_RECONCILIATION")


def send_receipt(prefix, proof):
    with tempfile.TemporaryDirectory(prefix="nox-print-receipt-") as directory:
        local = Path(directory) / RECEIPT_FILE
        local.write_text(json.dumps(proof, sort_keys=True) + "\n", encoding="utf-8")
        transfer = run([
            "rclone", "copyto", str(local), prefix + RECEIPT_FILE,
            "--immutable", "--retries", "1", "--low-level-retries", "1",
        ], 25)
        return transfer.returncode == 0


def main():
    check_expiry()
    prefix, packet = private_packet()
    proof = {
        "schema": "nox.k1.oneprint-stage-receipt.v1",
        "operation_id": OPERATION,
        "request_sha256": REQUEST_SHA256,
        "observed_utc": now().isoformat(),
    }
    try:
        stage_and_observe(packet, proof)
        proof["status"] = "STAGED_AND_PREFLIGHT_OBSERVED"
    except Hold as exc:
        proof.update(status="HOLD", reason=str(exc))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        proof.update(status="HOLD", reason=type(exc).__name__)

    sent = send_receipt(prefix, proof)
    print("NOX_ONEPRINT_" + proof["status"])
    if proof.get("reason"):
        print("NOX_ONEPRINT_" + proof["reason"])
    print("NOX_ONEPRINT_PRIVATE_RECEIPT_SENT" if sent else "NOX_ONEPRINT_PRIVATE_RECEIPT_HOLD")
    return 0 if sent and proof["status"] == "STAGED_AND_PREFLIGHT_OBSERVED" else 75


try:
    raise SystemExit(main())
except Hold as exc:
    print("NOX_ONEPRINT_" + str(exc))
    raise SystemExit(75)
except (OSError, ValueError, subprocess.SubprocessError) as exc:
    print("NOX_ONEPRINT_" + type(exc).__name__)
    raise SystemExit(75)
PY
