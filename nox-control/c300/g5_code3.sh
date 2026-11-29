echo "K1: g5_code3"
F=/workspace/nox/web/pkg/server/chat_core.py
sed -n 1652,1670p $F | cut -c1-500
echo ...
grep -n "_gate_flags_hint\|def _jf_revise" $F | head; 
D=/workspace/nox/state/g5; wc -l $D/pe_base.keep; date -u +%H:%M
echo END
