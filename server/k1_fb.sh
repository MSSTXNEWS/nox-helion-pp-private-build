cd /workspace/nox/web/pkg/server
s(){ cut -c1-190; }
echo "== HOLD"; grep -rn "FastBackendHold" --include=*.py . /workspace/nox/cascade 2>/dev/null | grep -v bak | head -8 | s
F=$(grep -rl "class FastBackendHold" --include=*.py . /workspace/nox/cascade 2>/dev/null | head -1); [ -n "$F" ] && for L in $(grep -n "raise FastBackendHold" $F | cut -d: -f1 | head -4); do echo "-- $L"; sed -n "$((L-7)),${L}p" $F | s; done
echo "== IDENT"; L=$(grep -n "def _ident_bad" chat_core.py | cut -d: -f1); sed -n "$((L-8)),$((L+14))p" chat_core.py | s
echo "== HOLDFILES"; ls /workspace/nox/state/*hold* /workspace/nox/state/*HOLD* /workspace/nox/state/web/*hold* /workspace/nox/state/*fast* 2>/dev/null
