echo "K1: g5_st"
D=/workspace/nox/state/g5; ls -la $D | awk '{print $5,$8,$9}'; for f in $D/base_*.out; do echo "== $f"; cut -c1-1200 $f | head -12; done; wc -l $D/*.keep 2>/dev/null; ls /workspace/nox/state/LIVE_TURN /workspace/nox/agent/LIVE_TURN 2>&1 | head -2
echo END
