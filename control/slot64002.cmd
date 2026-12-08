set -eu
umask 077
python3 -I -B - <<'PY'
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile

NONCE = "8c770f46e5b14687bebf1072bb83984d"
REQUEST_SHA = "34d1ea70f4ff9d27bd2a870c7ce384779c7d5c4206d83d7a80db68f446483dd8"
EXPIRES = datetime.datetime.fromisoformat("2026-12-08T19:31:58+00:00")
NAME = f"NOX_K1_PROBE_{NONCE}"
ROOT = Path("/workspace/nox")

def capture(args, timeout=5):
    try:
        proc = subprocess.run(
            args, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=timeout, check=False,
        )
        return proc.returncode, proc.stdout
    except (OSError, subprocess.SubprocessError):
        return None, b""

def file_observation(path):
    try:
        metadata = path.lstat()
        return {"present": True, "regular": path.is_file() and not path.is_symlink(),
                "size": metadata.st_size}
    except FileNotFoundError:
        return {"present": False}
    except OSError:
        return {"present": None}

def observe():
    boot = Path("/proc/sys/kernel/random/boot_id")
    instance = os.environ.get("CONTAINER_ID", "")
    proof = {
        "schema": "nox.k1.status-probe.v2",
        "nonce": NONCE,
        "request_sha256": REQUEST_SHA,
        "observed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "hostname": socket.gethostname(),
        "instance_from_env": int(instance) if instance.isdecimal() else None,
        "boot_sha256": hashlib.sha256(boot.read_bytes().strip()).hexdigest(),
        "disk_free_bytes": shutil.disk_usage(ROOT).free,
    }
    conn = http.client.HTTPConnection("127.0.0.1", 8790, timeout=3)
    try:
        conn.request("GET", "/canon/queue", headers={"Connection": "close"})
        proof["queue_http"] = conn.getresponse().status
    except (OSError, http.client.HTTPException) as exc:
        proof["queue_http_error"] = type(exc).__name__
    finally:
        conn.close()
    code, raw = capture(["ss", "-H", "-ltnp", "( sport = :8790 or sport = :8304 or sport = :8210 )"])
    proof["listeners"] = raw.decode("utf-8", "replace").splitlines()[:24] if code == 0 else None
    code, raw = capture(["supervisorctl", "status"], timeout=8)
    names = {"nox_control_poll", "nox_dispatch_brain", "nox_selfwork", "nox_owner_active",
             "nox_gpu_owner_v1", "nox_cascade", "nox_self_build", "nox_cascade_draft_recovery",
             "nox_auto15_exec_monitor"}
    services = {}
    for line in raw.decode("utf-8", "replace").splitlines():
        columns = line.split()
        if len(columns) >= 2 and (columns[0] in names or re.fullmatch(r"nox_auto15_exec_(0[1-9]|1[0-5])", columns[0])):
            services[columns[0]] = columns[1]
    proof["supervisor_exit"] = code
    proof["services"] = services
    paths = {
        "owner_adapter": "ops/nox_native_owner_port_v12.py",
        "owner_binding": "state/nox_owner_auto15_binding.json",
        "native_readers": "ops/nox_g06_native_readers.py",
        "private_checkout": "ops/oneprint-selfwrite-v2/.git",
        "poller_heartbeat": "state/poller.hb",
    }
    proof["bindings"] = {name: file_observation(ROOT / path) for name, path in paths.items()}
    stops = ("STOP", "STOP_ALL", "stop.active", "stop_global", "NOX_STOP", "owner_stop.active")
    proof["stop_marker_present"] = any(os.path.lexists(base / name) for base in (ROOT, ROOT / "state") for name in stops)
    return proof

if datetime.datetime.now(datetime.timezone.utc) >= EXPIRES:
    print("NOX_PROBE_EXPIRED")
    raise SystemExit(75)
if not ROOT.is_dir():
    print("NOX_PROBE_NO_NATIVE_ROOT")
    raise SystemExit(75)

# Match a private challenge before using any Drive remote for the response.
rc, data = capture(["rclone", "listremotes", "--long"])
if rc != 0:
    print("NOX_PROBE_PRIVATE_REMOTE_UNAVAILABLE")
    raise SystemExit(75)
remotes = [
    p[0] for line in data.decode(errors="replace").splitlines()
    if len(p := line.split()) == 2 and p[1] == "drive"
    and re.fullmatch(r"[A-Za-z0-9_-]+:", p[0])
][:6]
for remote in remotes:
    for folder in ("NOX-Reports/", ""):
        prefix = remote + folder
        rc, data = capture(["rclone", "cat", prefix + NAME + ".request.json", "--head", "1024", "--retries", "1", "--low-level-retries", "1"])
        if rc != 0 or hashlib.sha256(data).hexdigest() != REQUEST_SHA:
            continue
        request = json.loads(data)
        if request.get("schema") != "nox.k1.status-request.v2" or request.get("nonce") != NONCE:
            continue
        if request.get("expected_hostname") != socket.gethostname():
            continue
        instance = os.environ.get("CONTAINER_ID")
        if instance and instance.isdecimal() and int(instance) != request.get("expected_instance"):
            continue
        proof = observe()
        with tempfile.TemporaryDirectory(prefix="nox-k1-probe-") as temp:
            path = Path(temp, NAME + ".receipt.json")
            path.write_text(json.dumps(proof, sort_keys=True) + "\n")
            rc, _ = capture(["rclone", "copyto", str(path), prefix + path.name, "--immutable", "--retries", "1", "--low-level-retries", "1"], timeout=20)
            print("NOX_PROBE_PRIVATE_RECEIPT_SENT" if rc == 0 else "NOX_PROBE_PRIVATE_RECEIPT_HOLD")
            raise SystemExit(0 if rc == 0 else 75)
print("NOX_PROBE_NO_BOUND_PRIVATE_DESTINATION")
raise SystemExit(75)
PY
