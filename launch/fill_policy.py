#!/usr/bin/env python3
"""Fill swap policy + codec adapters from LIVE K1 state (read-only). Writes state/swap/policy.json, state/swap/llama-swap.yaml (plan only),
state/swap/protected_weights.txt, state/codec/adapters.json. Never creates state/swap/APPLY (running llama-server procs are not llama-swap managed)."""
import json, os, re, subprocess, shlex
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=30).stdout
models, prot = [], set()
for l in sh("ps -eo args | grep -E 'llama-server|ik_llama-server' | grep -v grep").splitlines():
    a = shlex.split(l)
    g = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    m, port, alias, ngl = g("-m"), g("--port"), g("--alias"), g("-ngl")
    if not (m and port): continue
    sz = round(os.path.getsize(m) / 2**30, 2) if os.path.exists(m) else None
    gpu = int(ngl or 0) > 0
    prot.add(m); mm = g("--mmproj"); mm and prot.add(mm)
    models.append({"name": alias or os.path.basename(m), "size_gb": sz if gpu else 0, "file_gb": sz, "port": int(port), "path": m,
                   "tier": "HOT" if (alias == "nox" or gpu) else "WARM", "chat_priority": alias == "nox", "gpu": gpu, "cmd": " ".join(a)})
os.makedirs(f"{ROOT}/state/swap", exist_ok=True); os.makedirs(f"{ROOT}/state/codec", exist_ok=True)
json.dump({"gpu_gb": 48, "models": models, "note": "observed from ps; not llama-swap managed; plan-only"}, open(f"{ROOT}/state/swap/policy.json", "w"), indent=1)
open(f"{ROOT}/state/swap/protected_weights.txt", "w").write("\n".join(sorted(prot)) + "\n")
open(f"{ROOT}/state/swap/llama-swap.yaml", "w").write("# plan only, port 8290; managed models >=8300\nmodels:\n" + "".join(f"  {m['name']}:\n    cmd: {json.dumps(m['cmd'])}\n    proxy: http://127.0.0.1:{m['port']}\n" for m in models if not m["chat_priority"]))
ad = []
for l in sh("supervisorctl status").splitlines():
    p = l.split()
    if len(p) >= 2: ad.append({"program": p[0], "state": p[1], "channel": f"sup.{p[0]}", "schema": {"op": "STATUS", "fields": ["program", "state", "pid"]}, "readonly": True})
json.dump(ad, open(f"{ROOT}/state/codec/adapters.json", "w"), indent=1)
print(json.dumps({"models": [(m["name"], m["size_gb"], m["port"], m["tier"]) for m in models], "protected": len(prot), "adapters": len(ad)}))
