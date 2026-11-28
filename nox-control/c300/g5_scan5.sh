echo "K1: g5_scan5"
F=/workspace/nox/web/pkg/server/chat_core.py
sed -n 1537,1556p $F | cut -c1-420
echo ---
grep -nE "passport|паспорт" $F | cut -c1-200 | head -20
echo ---; ls /workspace/nox/state | grep -iE "passport|pasp|persona|canon" | head; ls /workspace/nox/ops/persona | head -20
echo END
