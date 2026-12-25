cd /workspace/nox/web/pkg/server
s(){ cut -c1-180; }
echo "== WHERE"; grep -n "cascade_unavailable" *.py | grep -v bak | head -5 | s
F=$(grep -l "cascade_unavailable" foreground_cascade_v1.py chat_core.py 2>/dev/null | head -1); for L in $(grep -n "cascade_unavailable" $F | cut -d: -f1 | head -3); do echo "-- $F:$L"; sed -n "$((L-12)),$((L+1))p" $F | s; done
echo "== BIND"; grep -n -E "class BindingError|raise BindingError\(" foreground_cascade_v1.py | head -14 | s
echo "== DRY"; python3 - <<'P' 2>&1 | tail -12
import sys,traceback,re,inspect
sys.path.insert(0,"."); sys.dont_write_bytecode=True
import foreground_cascade_v1 as F
for n in ("preflight","bind","check","ready","roster","bindings","load_bindings"):
    f=getattr(F,n,None)
    if callable(f) and not [p for p in inspect.signature(f).parameters.values() if p.default is p.empty]:
        try: print(n,"->",str(f())[:250])
        except Exception as e: print(n,"ERR",type(e).__name__,str(e)[:250])
print("funcs",[n for n,v in vars(F).items() if callable(v) and not n.startswith("__")][:30])
P
echo "== ROOT"; sed -n 512,520p web_server.py | s; ls /workspace/nox/web/site/index.html && head -c 300 /workspace/nox/web/site/index.html; echo
