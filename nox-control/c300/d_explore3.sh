echo "K1: d_explore3"
N=/workspace/nox
$N/venv/bin/python -I - <<'PY'
import sys,json,glob,os
sys.path[:0]=["/workspace/nox/brain/GROW/upgrade","/workspace/nox/brain/SLP","/workspace/nox/ops/dpo","/workspace/nox/ops"]
import soul_recognition as SR
S=SR.SITUATIONS; print("SR n",len(S),"keys",sorted(S[0].keys()))
print("ids", [(s["id"], s.get("crit")) for s in S])
G="/workspace/nox/distill_v2/gates"
fs=sorted(glob.glob(G+"/*.json"),key=os.path.getmtime)[-12:]
for f in fs:
    try:d=json.load(open(f))
    except Exception: continue
    if "soul" in d:
        s=d["soul"]; print(os.path.basename(f), d.get("tag"), "soul",s.get("share"),s.get("recognized"),s.get("n"),"crit",s.get("crit_failed"), "keys",sorted(s.keys()))
        print("  fid",d["fid"].get("score"),"fidcrit",d["fid"].get("critical_failures")[:5], "mb",d.get("mb",{}).get("overall"))
PY
