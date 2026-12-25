cd /workspace/nox
F=ops/nox_manager/nox_manager_loop.py
grep -n "__main__" $F | tail -1
grep -q "__main__" $F && timeout 40 venv/bin/python -c '
import sys,json; sys.path.insert(0,"ops/nox_manager"); sys.dont_write_bytecode=True
import nox_manager_loop as m
try:
    s=m._fast_rpc(__import__("pathlib").Path("/workspace/nox"))
    r=s.get("resources",{})
    print("RES",{k:r.get(k) for k in ("fresh","resources_ok","chat_state","chat_busy","draw_busy","model_permitted")})
    print("ADM",str(s.get("admission"))[:300]); print("acceptance",s.get("acceptance_ready"),"slots",str(s.get("slots"))[:200])
    print("FG",str(s.get("foreground"))[:200])
except Exception as e: print("ERR",type(e).__name__,str(e)[:300])
' 2>&1 | tail -8
echo ---S; supervisorctl status 2>&1 | grep -iE "swarm|roy|queue|worker|draft|worm|manager|owner|hotpath|orch" | head -20
ls STOP state/STOP state/bus/OFF state/*.off 2>/dev/null | head; df -h /workspace | tail -1
