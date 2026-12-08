set -eu
umask 077
python3 - <<'PY'
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile

NONCE = "e7a38d01d86bd094295d615c"
REQUEST_SHA = "af52e5bb675ea387974118cc15da9a3f398237eaf3b9a014fb0a432cbb60efb8"
NAME = f"NOX_K1_PROBE_{NONCE}"
EXPIRES = datetime.datetime.fromisoformat('2026-12-08T16:56:33.751255+00:00')
STATUSES = ("nox_control_poll", "nox_dispatch_brain", "nox_selfwork",
            "nox_owner_active", "nox_gpu_owner_v1", "nox_cascade",
            "nox_self_build", "nox_auto15_exec_monitor")
ROOT = Path("/workspace/nox")

def capture(args, timeout=8):
    try:
        p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return None, b""
    return p.returncode, p.stdout

if datetime.datetime.now(datetime.timezone.utc) >= EXPIRES:
    print("NOX_PROBE_EXPIRED")
    raise SystemExit(75)

if not ROOT.is_dir():
    print("NOX_PROBE_NO_NATIVE_ROOT")
    raise SystemExit(75)

proof = {
    "schema": "nox.k1.status-probe.v1",
    "nonce": NONCE,
    "observed_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "source": "existing-ops-poller",
    "host_sha": hashlib.sha256(socket.gethostname().encode()).hexdigest(),
    "disk_free_bytes": shutil.disk_usage(ROOT).free,
    "readers_present": (ROOT / "ops/nox_g06_native_readers.py").is_file(),
    "owner_adapter_present": (ROOT / "ops/nox_native_owner_port_v12.py").is_file(),
}
instance = os.environ.get("CONTAINER_ID", "")
proof["instance"] = int(instance) if re.fullmatch(r"[0-9]{1,14}", instance) else None
boot = Path("/proc/sys/kernel/random/boot_id")
proof["boot_sha"] = hashlib.sha256(boot.read_bytes().strip()).hexdigest() if boot.is_file() else None
rc, data = capture(["supervisorctl", "status"], timeout=12)
statuses = {}
for row in data.decode(errors="replace").splitlines():
    p = row.split()
    if len(p) > 1 and (p[0] in STATUSES or re.fullmatch(r"nox_auto15_exec_[0-9]{2}", p[0])):
        statuses[p[0]] = p[1]
proof["supervisor_rc"] = rc
proof["services"] = statuses
proof["auto15_running"] = sum(
    state == "RUNNING" and re.fullmatch(r"nox_auto15_exec_[0-9]{2}", program) is not None
    for program, state in statuses.items()
)

# Summarize only the selected legacy receipts; never disclose raw log contents.
for name in ("97691", "97724", "97725"):
    candidates = list((ROOT / "state/control_receipts_v1").glob(f"*{name}*"))[:3]
    candidates.append(ROOT / f"control_reports/slot{name}.txt")
    tags = set()
    for path in candidates:
        try:
            if path.is_file() and not path.is_symlink() and path.stat().st_size <= 80000:
                data = path.read_text(errors="replace")
                tags.update(re.findall(r"\bHOLD_[A-Z0-9_]{2,64}\b", data))
        except OSError:
            pass
    if tags:
        proof.setdefault("prior_holds", {})[name] = sorted(tags)[:12]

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
        with tempfile.TemporaryDirectory(prefix="nox-k1-probe-") as temp:
            path = Path(temp, NAME + ".receipt.json")
            path.write_text(json.dumps(proof, sort_keys=True) + "\n")
            rc, _ = capture(["rclone", "copyto", str(path), prefix + path.name, "--retries", "1", "--low-level-retries", "1"], timeout=20)
            print("NOX_PROBE_PRIVATE_RECEIPT_SENT" if rc == 0 else "NOX_PROBE_PRIVATE_RECEIPT_HOLD")
            raise SystemExit(0 if rc == 0 else 75)
print("NOX_PROBE_NO_BOUND_PRIVATE_DESTINATION")
raise SystemExit(75)
PY
