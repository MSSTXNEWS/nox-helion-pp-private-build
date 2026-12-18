#!/bin/sh
# Installs ONLY under $ACCEL (default /workspace/nox/accel). Touches no services/configs/ports. Rollback: install/rollback.sh
set -e
ACCEL=${ACCEL:-/workspace/nox/accel}; [ -e /workspace/nox/channel/STOP ] && { echo STOP; exit 0; }
FREE=$(df -BG --output=avail /workspace | tail -1 | tr -dc 0-9); [ "$FREE" -ge 30 ] || { echo "disk free ${FREE}G < reserve+margin"; exit 1; }
mkdir -p $ACCEL/bin $ACCEL/run
[ -d $ACCEL/venv ] || python3 -m venv $ACCEL/venv
$ACCEL/venv/bin/pip install -q --no-cache-dir msgpack zstandard pyyaml pytest
# llama-swap binary (latest release, linux amd64) via python urllib (K1 egress is allowlisted)
python3 - <<PY
import urllib.request, json, tarfile, io, os
r = json.load(urllib.request.urlopen("https://api.github.com/repos/mostlygeek/llama-swap/releases/latest", timeout=30))
a = [x for x in r["assets"] if "linux_amd64" in x["name"] and x["name"].endswith(".tar.gz")][0]
b = urllib.request.urlopen(a["browser_download_url"], timeout=120).read()
t = tarfile.open(fileobj=io.BytesIO(b)); m = [x for x in t.getmembers() if x.name.endswith("llama-swap")][0]
open("$ACCEL/bin/llama-swap", "wb").write(t.extractfile(m).read()); os.chmod("$ACCEL/bin/llama-swap", 0o755)
print("llama-swap", r["tag_name"], a["name"], a["size"])
PY
$ACCEL/bin/llama-swap -version 2>&1 | head -2 || true
echo "installed to $ACCEL"
