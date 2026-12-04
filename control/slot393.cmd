set -eu
python3 -I - <<'PY'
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

checks=out.get("checks",{})
code=0
for i,name in enumerate(["backend","life_python","life_node","cascade_budget"]):
    s=checks.get(name,"")
    state=0 if s=="PASS" else 1 if s.startswith("FAIL") else 2 if s.startswith("NOT_RUN") else 3
    code+=state*(4**i)
print("SLOT390_DIAG_V1", code)
raise SystemExit(code)
PY
