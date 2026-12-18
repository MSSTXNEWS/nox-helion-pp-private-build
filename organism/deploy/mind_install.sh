#!/bin/bash
# nox mind extras installer. --dry-run (default): tests only, nothing changed. --apply: copies extras, adds ONE guarded line to life.tick, MIND_MODE=dry. Idempotent.
cd /workspace/nox 2>/dev/null || { echo "no /workspace/nox"; exit 1; }
[ -e channel/STOP ] && { echo STOP; exit 0; }
ROOT=/workspace/nox; SRC="$(cd "$(dirname "$0")/.." && pwd)"; SVC=$ROOT/services/nox_svc; LIFE=$SVC/life.py; ACT=${1:---dry-run}
[ -d $SVC/nox_organism_core ] || { echo "nox_organism_core missing"; exit 2; }
[ -f "$LIFE" ] || { echo "life.py missing"; exit 2; }
FREE=$(df -BG --output=avail $ROOT | tail -1 | tr -dc 0-9); [ "${FREE:-0}" -lt 23 ] && { echo "SSD reserve crossed (free ${FREE}G)"; exit 3; }
python3 -m unittest discover -s "$SRC/tests" -p 'test_extras.py' > /tmp/mind_ut.log 2>&1; UT=$?; tail -3 /tmp/mind_ut.log
[ $UT -eq 0 ] || { echo TESTS_FAILED; exit 4; }
python3 -m py_compile $SRC/nox_organism_core/extras/*.py && echo compile_ok || exit 5
[ "$ACT" = "--apply" ] || { echo "dry-run only; nothing changed"; exit 0; }
rm -rf $SVC/nox_organism_core/extras.new && cp -r $SRC/nox_organism_core/extras $SVC/nox_organism_core/extras.new && rm -rf $SVC/nox_organism_core/extras && mv $SVC/nox_organism_core/extras.new $SVC/nox_organism_core/extras
find $SVC/nox_organism_core/extras -name __pycache__ -prune -exec rm -rf {} +
mkdir -p $ROOT/soul $ROOT/state/mind; [ -e $ROOT/soul/MIND_MODE ] || echo dry > $ROOT/soul/MIND_MODE
if ! grep -q NOX_MIND_HOOK $LIFE; then
  cp $LIFE $LIFE.pre_mind
  python3 - "$LIFE" <<'PY'
import sys
f=sys.argv[1]; s=open(f).read(); a="def tick():\n"; assert a in s
s=s.replace(a, a+"    try:  # NOX_MIND_HOOK\n        from .nox_organism_core.extras import glue as _mg; _mg.tick_hook()\n    except Exception: pass\n",1)
open(f,"w").write(s)
PY
fi
python3 -c "import sys; sys.path.insert(0,'$SVC/..'); import nox_svc.life; import nox_svc.nox_organism_core.extras.glue" && echo "import ok"
echo "installed (MIND_MODE=$(cat $ROOT/soul/MIND_MODE)); restart nox_svc_nox_life to load. rollback: bash $SRC/deploy/mind_rollback.sh"
