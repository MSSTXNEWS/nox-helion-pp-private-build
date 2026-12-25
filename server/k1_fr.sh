cd /workspace/nox
sed -n 568,592p ops/nox_manager/nox_manager_loop.py | cut -c1-170
echo ---CFG; head -c 700 config/managed_fast_backends.v1.json; echo
echo ---C; grep -n "_k1_fast_ok\b" -A9 web/pkg/server/chat_core.py | head -22 | cut -c1-170; grep -n "FastBackendHold\|fast_hold\|HOLD" web/pkg/server/foreground_cascade_v1.py | head -8 | cut -c1-170
echo ---R; grep -rhoE "fast_[a-zA-Z_0-9]+(:[a-z_A-Z0-9 ]+)?" --include=*.json --include=*.jsonl state/nox_manager* state/*fast* state/*manager* 2>/dev/null | sort | uniq -c | sort -rn | head -15
ls -t state/*fast* state/*manager* logs/*manager* 2>/dev/null | head -8
L=$(ls -t logs/*manager* 2>/dev/null | head -1); tail -n 5 "$L" | cut -c1-300
