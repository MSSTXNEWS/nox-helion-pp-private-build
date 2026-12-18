#!/bin/bash
# nox_organism_core wave 1 installer. Default: --dry-run. --apply installs in MODE=diagnose. Idempotent.
cd /workspace/nox 2>/dev/null || { echo "no /workspace/nox"; exit 1; }
[ -e channel/STOP ] && { echo STOP; exit 0; }
ROOT=/workspace/nox; SRC="$(cd "$(dirname "$0")/.." && pwd)"; SVC=$ROOT/services/nox_svc; LIFE=$SVC/life.py
ACT=${1:---dry-run}
echo "src=$SRC target=$SVC/nox_organism_core life=$LIFE action=$ACT"
[ -f "$LIFE" ] || { echo "life.py missing (services not installed)"; exit 2; }
FREE=$(df -P --output=avail -BG $ROOT | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -lt 23 ] && { echo "SSD reserve 22GiB would be crossed (free ${FREE}G)"; exit 3; }
python3 -m unittest discover -s "$SRC/tests" 2>&1 | tail -3
[ "$ACT" = "--apply" ] || { echo "dry-run only; nothing changed"; exit 0; }
mkdir -p $ROOT/soul; [ -e $ROOT/soul/MODE ] || echo diagnose > $ROOT/soul/MODE
rm -rf $SVC/nox_organism_core.new && cp -r $SRC/nox_organism_core $SVC/nox_organism_core.new && rm -rf $SVC/nox_organism_core && mv $SVC/nox_organism_core.new $SVC/nox_organism_core
find $SVC/nox_organism_core -name __pycache__ -prune -exec rm -rf {} +
if ! grep -q NOX_ORGANISM_HOOK $LIFE; then
  cp $LIFE $LIFE.pre_organism
  python3 - "$LIFE" <<'PY'
import sys
f=sys.argv[1]; s=open(f).read()
a="def tick():\n"
assert a in s
s=s.replace(a, a+"    try:  # NOX_ORGANISM_HOOK\n        from .nox_organism_core import life_glue; life_glue.start()\n    except Exception: pass\n",1)
open(f,"w").write(s)
PY
fi
python3 -c "import sys; sys.path.insert(0,'$SVC/..'); import nox_svc.life" && echo "life import ok"
echo "installed (MODE=$(cat $ROOT/soul/MODE)). Restart nox_svc_nox_life via supervisor to load; rollback: bash $SRC/deploy/rollback.sh"
