set -eu
timeout 70s python3 -I - <<'PY'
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

import configparser, shutil, subprocess
folder="NOX test receipts b7d36e49"
exe=shutil.which("rclone")
if not out["seen"] or not exe:
    print("NOX_DRIVE_HOLD: missing receipt or rclone")
    raise SystemExit(0)
candidates=[]
for cf in dict.fromkeys((os.environ.get("RCLONE_CONFIG",""),str(Path.home()/".config/rclone/rclone.conf"),"/workspace/nox/rclone.conf","/workspace/nox/.config/rclone/rclone.conf")):
    if not cf or not Path(cf).is_file():
        continue
    c=configparser.ConfigParser(interpolation=None)
    try:
        c.read(cf)
        for key in c.sections():
            cfg=c[key]
            if (re.fullmatch(r"[a-zA-Z0-9_-]+",key) and cfg.get("type")=="drive" and cfg.get("token")
                and not any(cfg.get(k) for k in ("team_drive","service_account_file","service_account_credentials"))):
                candidates.append((cf,key))
    except (OSError,ValueError,configparser.Error):
        continue
def run(args, data=None):
    try:
        return subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                              text=True,timeout=12,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return None
for cfg,name in candidates[:3]:
    base=[exe,"--config",cfg]
    hit=run(base+["lsf","--dirs-only",name+":","--include","/"+folder+"/"])
    if hit is None or hit.returncode or hit.stdout.splitlines()!=[folder+"/"]:
        continue
    dest=name+":"+folder+"/NOX_SLOT390_RECEIPT.json"
    put=run(base+["rcat",dest],data+"\n")
    check=run(base+["cat",dest]) if put is not None and put.returncode==0 else None
    if check is not None and check.returncode==0 and check.stdout==data+"\n":
        print("NOX_DRIVE_VERIFIED")
        break
else:
    print("NOX_DRIVE_HOLD: owner folder not found or write/read-back failed")

PY
