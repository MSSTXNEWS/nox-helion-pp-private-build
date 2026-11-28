echo "K1: g5_scan3"
CC=$(find /workspace/nox -maxdepth 4 -name "chat_core.py" -not -path "*/bak*" 2>/dev/null | head -3); echo "cc=$CC"
for f in $CC; do md5sum $f | cut -c1-8; grep -nE "foreign_mark|guard_user_message|persona_guard|facts_tail|PRESSURE|chat_facts|SYSTEM_RULE|_gate_local|def _short_guard|inj_" $f | cut -c1-170 | head -40; done
echo END
