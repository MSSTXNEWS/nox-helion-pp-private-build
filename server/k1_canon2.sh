cd /workspace/nox/web/pkg/server
echo == GREP; for k in _FGC full_cascade native_token_budget WorkingContext wcp supercontext nox_mem 18220 conscious persona svod role_router 8200; do printf '%s=%s ' $k $(grep -c -i -- "$k" chat_core.py); done; echo
echo == PORTS; for p in 8091 8104 8190 8200 18220 8122 8085 8084; do printf '%s:%s ' $p $(curl -s -o /dev/null -m 3 -w '%{http_code}' http://127.0.0.1:$p/health); done; echo
echo == META; python3 - <<'P'
import glob,os,json
for p in sorted(glob.glob("/workspace/nox/state/web/web_conv/qa-q*.json"),key=os.path.getmtime)[-5:]:
    d=json.load(open(p)); ms=d.get("messages",d) if isinstance(d,dict) else d
    q=[m for m in ms if m.get("role")=="user"]; a=ms[-1]
    print("Q:",(q[-1].get("content","") if q else "")[:50]); print("A:",str(a.get("content",""))[:140].replace("\n"," "))
    print("M:",json.dumps({k:v for k,v in a.items() if k not in("content","role","ts")},ensure_ascii=False)[:420])
P
