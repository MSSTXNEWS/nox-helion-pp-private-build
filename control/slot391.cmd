set -eu
timeout 8s python3 -I - <<'PY'
import json, os, re, stat
from datetime import datetime, timezone
from pathlib import Path
src=Path("/workspace/nox/control_reports/slot390.txt")
out={"schema":"nox.slot390.receipt.v1","slot":390,"seen":False}
try:
    with src.open("rb") as f:
        lines=f.read(16384).decode("utf-8","replace").splitlines()
    m=re.fullmatch(r"# slot390\.cmd\s+\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\s+rc=(0|1|78|TIMEOUT|ERR)\s+\([^)]*\)",lines[0])
    if not m:
        raise ValueError
    labels="pinned_checkout backend life_python life_node cascade_budget cascade_holder cascade_fx selfwork ops".split()
    found={}
    for line in lines[1:]:
        p=re.fullmatch(r"VERIFY ([a-z_]+) (PASS|FAIL rc=\d{1,3}|NOT_RUN missing_runtime)",line)
        if p and p[1] in labels:
            found[p[1]]=p[2]
    out.update(seen=True,exit=m[1],checks=found,
               at=datetime.fromtimestamp(src.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
except (OSError,ValueError,IndexError):
    pass
data=json.dumps(out,ensure_ascii=True,separators=(",",":"))
print("NOX_SLOT390_RECEIPT "+data)
try:
    dest="/proc/1/fd/1"
    if stat.S_ISFIFO(os.stat(dest).st_mode) or stat.S_ISCHR(os.stat(dest).st_mode):
        fd=os.open(dest,os.O_WRONLY|os.O_NONBLOCK|os.O_NOCTTY)
        try:
            os.write(fd,("NOX_SLOT390_RECEIPT "+data+"\n").encode("ascii"))
        finally:
            os.close(fd)
    else:
        print("VAST_LOG_NOT_AVAILABLE")
except OSError:
    print("VAST_LOG_NOT_AVAILABLE")
PY
