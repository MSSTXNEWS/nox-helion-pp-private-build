set -eu
cd /workspace/nox
src=/workspace/nox/control_repo/deploy/nox_exec_v12_canary.py
test -f "$src" && test ! -L "$src"
actual=$(git -C /workspace/nox/control_repo hash-object "$src")
test "$actual" = "019277717b13102004ded6e89bfaec1945d17a87" || { echo "NOX_V12_HOLD=SOURCE_SHA_MISMATCH"; exit 91; }
printf '%s\n' 'NOX_EXEC_V12_K1_CANARY_START=1' 'NOX_EXEC_V12_PRODUCTION=HOLD' 'NOX_EXEC_V12_PRODUCTION_WORKERS=0'
python3 -B - "$src" <<'PY'
import ast, pathlib, sys
p=pathlib.Path(sys.argv[1])
ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
print("NOX_EXEC_V12_SYNTAX=PASS")
PY
python3 -B "$src" selftest
python3 -B - "$src" <<'PY'
import os, subprocess, sys
src=sys.argv[1]
s=os.statvfs('/workspace/nox')
disk=s.f_bavail*s.f_frsize
ram=0
try:
    for line in open('/proc/meminfo'):
        if line.startswith('MemAvailable:'):
            ram=int(line.split()[1])*1024
            break
except Exception:
    pass
print('NOX_EXEC_V12_DISK_AVAILABLE_GIB=%.3f' % (disk/1073741824))
print('NOX_EXEC_V12_RAM_AVAILABLE_GIB=%.3f' % (ram/1073741824))
if disk < 8*1073741824 or ram < 2*1073741824:
    print('NOX_EXEC_V12_K1_DEMO=HOLD_RESOURCE_GATE')
else:
    rc=subprocess.call([sys.executable,'-B',src,'demo','--state-dir','/workspace/nox/state/nox_exec_v12_canary'])
    if rc!=0:
        print('NOX_EXEC_V12_K1_DEMO=FAIL')
        sys.exit(rc)
    print('NOX_EXEC_V12_K1_DEMO=LOCAL_CANDIDATE_ONLY')
PY
printf '%s\n' 'NOX_EXEC_V12_SERVER_TEST_DONE=1' 'NOX_EXEC_V12_COMBANK=NOT_CONNECTED' 'NOX_EXEC_V12_PRODUCTION=HOLD'
