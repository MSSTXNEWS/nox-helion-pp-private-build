echo "K1: g5_sr1"
cd /workspace/nox/brain/GROW/upgrade && python3 -I - <<'PY'
import sys,json,inspect
sys.path.insert(0,".")
import soul_recognition as SR
S=SR.SITUATIONS
print(len(S), list(S[0].keys()) if isinstance(S[0],dict) else type(S[0]))
print([x["id"] for x in S])
print([n for n in dir(SR) if not n.startswith("_")][:60])
PY
ls /workspace/nox/ops/dpo | grep -iE "hold|eval|frozen" | head -20
echo END
