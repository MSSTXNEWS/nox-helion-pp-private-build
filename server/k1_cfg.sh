cd /workspace/nox; C=web/pkg/server/chat_core.py
grep -n -E "cascade_config *=|def .*cascade_config|native_token_budget_not_bound|full_cascade_bound|cascade[_a-z]*\.json|_flag_on\(\"[a-z_]*casc" $C | head -14 | cut -c1-220
for f in $(grep -oE "[A-Za-z_/]*cascade[A-Za-z_0-9]*\.json" $C | sort -u); do p=$(find state config web/pkg -name "$(basename $f)" 2>/dev/null | head -1); echo "== $p"; head -c 700 "$p"; echo; done
echo == FLAGS; ls state | grep -E "\.(on|off)$" | tr '\n' ' '; echo
echo == STATUS; curl -s -m 10 127.0.0.1:8091/api/nox/status | head -c 900; echo
echo == ENABLERS; ls -t scripts/*casc* scripts/*enable* patches/*casc* logs/fix_cascade_reliable.txt 2>/dev/null | head -8; tail -12 logs/fix_cascade_reliable.txt 2>/dev/null | cut -c1-200
ls --time-style=+%H:%M -l $C | awk '{print $6,$7}'
