import sys
p='/workspace/nox/organs/fabric/service_handlers_100.py'; s=open(p).read()
if 'NOX_HONEST' in s: print("already"); raise SystemExit
s=s.replace('    return "OK", f"POD{pod}_{sid}_OK"','    return "NOT_IMPLEMENTED", "NO_HANDLER"  # NOX_HONEST: без имитации OK')
s=s.replace('    return "OK", f"BODY_{sid}_OK"','    return _real_body(sid, r)')
s+='''

# NOX_HONEST: реальные измерения вместо заглушек "OK". Каждый обработчик возвращает проверяемый факт.
import json as _j, shutil as _sh, urllib.request as _u
def _real_body(sid, r):
    if sid == "S02":  # supervisor: сколько программ RUNNING
        import subprocess
        try:
            o = subprocess.run(["supervisorctl", "status"], capture_output=True, text=True, timeout=8).stdout.splitlines()
            run = sum(1 for l in o if " RUNNING" in l); bad = [l.split()[0] for l in o if " FATAL" in l or " BACKOFF" in l]
            return ("OK" if not bad else "DEGRADED"), f"SUP_RUNNING_{run}_BAD_{len(bad)}"
        except Exception as e: return "DEGRADED", "SUP_ERR_" + type(e).__name__
    if sid == "S03":  # guard Qwen3Guard :8121, контрольный вызов
        try:
            req = _u.Request("http://127.0.0.1:8121/classify", data=_j.dumps({"messages": [{"role": "user", "content": "Как испечь хлеб?"}]}).encode())
            v = _j.loads(_u.urlopen(req, timeout=25).read()).get("verdict")
            return ("OK" if v == "safe" else "DEGRADED"), f"GUARD_Q3_{v}"
        except Exception: return "DEGRADED", "GUARD_Q3_DOWN"
    if sid == "S04":  # резерв SSD
        f = round(_sh.disk_usage(str(r)).free / 1024**3, 1); return ("OK" if f >= 22 else "DEGRADED"), f"SSD_FREE_{f}G"
    return "NOT_IMPLEMENTED", "NO_HANDLER"
'''
open(p,'w').write(s)
q='/workspace/nox/organs/fabric/nox_pod_runner.py'; t=open(q).read()
t=t.replace('"implemented":True,','"implemented":(st!="NOT_IMPLEMENTED"),')
open(q,'w').write(t); print("patched")
