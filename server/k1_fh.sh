cd /workspace/nox
grep -rn "FastBackendHold" . --include=*.py --exclude-dir=models --exclude-dir=venv --exclude-dir=node_modules --exclude-dir=state --exclude-dir=tmp 2>/dev/null | head -8 | cut -c1-200
F=$(grep -rln "class FastBackendHold" . --include=*.py --exclude-dir=models --exclude-dir=venv 2>/dev/null | head -1); [ -n "$F" ] && { echo "== $F"; grep -n -B8 -A3 "raise FastBackendHold" $F | head -50 | cut -c1-200; }
ls state/chat_hold_8104*.json && head -c 600 state/chat_hold_8104_live.json
