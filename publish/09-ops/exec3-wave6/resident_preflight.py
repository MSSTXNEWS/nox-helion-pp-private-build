"""Read-only proof of a quiet host and the already-loaded, direct llama endpoint."""
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time

PORT = 8104

def require_resident():
    if not shutil.which("ss") or not shutil.which("bwrap"):
        return "missing_isolation_or_socket_inventory"
    marker = Path("/workspace/nox/state/chat_active.json")
    try:
        s = marker.lstat()
        age = time.time() - s.st_mtime
        if not stat.S_ISREG(s.st_mode) or not 120 <= age <= 86400:
            return "idle_not_proven"
        inventory = subprocess.run(["ss", "-H", "-ltnp", "sport", "=", ":" + str(PORT)],
                                   capture_output=True, text=True, timeout=3, check=True).stdout.splitlines()
        if len(inventory) != 1:
            return "resident_listener_not_unique"
        row = inventory[0]
        if len(row) > 4000 or len(row.split()) < 6 or row.split()[3] not in (
                "127.0.0.1:8104", "0.0.0.0:8104"):
            return "resident_endpoint_not_proven"
        pid = re.findall(r'\("llama-server",pid=([1-9][0-9]{0,8}),fd=\d+\)', row)
        if len(pid) != 1 or len(re.findall(r"pid=", row)) != 1:
            return "resident_engine_not_proven"
        exe = os.readlink(f"/proc/{pid[0]}/exe")
        if Path(exe).name != "llama-server":
            return "resident_executable_not_proven"
        with open(f"/proc/{pid[0]}/cmdline","rb") as f:
            raw = f.read(16385)
        if len(raw) > 16384:
            return "resident_runtime_not_proven"
        args = raw.split(b"\x00")
        if (b"--model" not in args and b"-m" not in args) or b"--models-dir" in args:
            return "resident_model_not_proven"
        con = http.client.HTTPConnection("127.0.0.1", PORT, timeout=3)
        try:
            con.request("GET", "/health")
            r = con.getresponse()
            body = json.loads(r.read(4096))
            if r.status != 200 or not isinstance(body,dict) or body.get("status") != "ok":
                return "resident_model_not_ready"
        finally:
            con.close()
    except (OSError, ValueError, subprocess.SubprocessError, http.client.HTTPException):
        return "resident_or_idle_evidence_unavailable"
    return None

if __name__ == "__main__":
    reason = require_resident()
    if reason:
        print("VERIFY K1_RESIDENT NOT_RUN " + reason)
        raise SystemExit(75)
    print("VERIFY K1_RESIDENT_READY PASS")
