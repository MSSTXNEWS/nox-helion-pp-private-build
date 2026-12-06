set -eu
cd /workspace/nox
src=/workspace/nox/control_repo/deploy/nox_selfmodel_v12.py
test -f "$src" && test ! -L "$src"
actual=$(git -C /workspace/nox/control_repo hash-object "$src")
test "$actual" = "775f5756d1ae2127cbe89fd3c090a5e88b914ef5" || { echo "NOX_SELFMODEL_V12_HOLD=SOURCE_SHA_MISMATCH"; exit 91; }
printf '%s\n' 'NOX_SELFMODEL_V12_K1_TEST_START=1' 'NOX_V12_PRODUCTION=HOLD'
python3 -B - "$src" <<'PY'
import ast, pathlib, sys
p=pathlib.Path(sys.argv[1])
ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
print("NOX_SELFMODEL_V12_SYNTAX=PASS")
PY
python3 -B "$src" selftest
python3 -B - "$src" <<'PY'
import os,subprocess,sys
s=os.statvfs('/workspace/nox')
available=s.f_bavail*s.f_frsize
print('NOX_SELFMODEL_V12_DISK_AVAILABLE_GIB=%.3f' % (available/1073741824))
if available<5.2*1073741824:
    print('NOX_SELFMODEL_V12_MONITOR=HOLD_DISK_PRESSURE')
else:
    rc=subprocess.call([sys.executable,'-B',sys.argv[1],'once',
                        '--root','/workspace/nox/state/nox_selfmodel_v12'])
    print('NOX_SELFMODEL_V12_ONCE_RC=%s' % rc)
    if rc!=0: sys.exit(rc)
PY
printf '%s\n' 'NOX_SELFMODEL_V12_MONITOR_ONCE_DONE=1' 'NOX_SELFMODEL_V12_DAEMON=NOT_STARTED' 'NOX_SELFMODEL_V12_AUTO_PATCH=STAGING_ONLY'
