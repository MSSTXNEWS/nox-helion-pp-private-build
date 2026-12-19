import re,sys,os
F=os.environ.get('K1X_WS','/workspace/nox/web/pkg/server/web_server.py')
s=open(F,encoding='utf-8').read()
if '_v7_health_routes' in s: print('already'); sys.exit(0)
m=re.search(r'^([ \t]*)if p == "/v7/health": return self\._v7_health\(\)\n',s,re.M)
assert m, 'anchor1'
s=s[:m.end()]+m.group(1)+'if p == "/v7/health/routes": return self._v7_health_routes()\n'+s[m.end():]
m2=re.search(r'^([ \t]*)def _v7_vapid\(self\):',s,re.M); assert m2,'anchor2'
i=m2.group(1)
meth='''def _v7_health_routes(self):
    # k1x: read-only; works только при реальном свежем LIVE-пробе; events без записи не отдаём
    import glob as _g
    now = int(time.time() * 1000); routes = {}; events = {}
    for fp in sorted(_g.glob("/workspace/nox/state/health/*.json")):
        try:
            r = json.load(open(fp))
            if not (isinstance(r, dict) and str(r.get("schema", "")).startswith("nox.health.v1") and r.get("service")): continue
            st, ts = r.get("status"), r.get("ts")
            fresh = isinstance(ts, (int, float)) and time.time() - ts < 300
            if st == "OK" and fresh: state, why = "works", "LIVE probe OK"
            elif st == "HOLD": state, why = "hold", "HOLD"
            else: state, why = "no-data", "status=%s fresh=%s" % (st, fresh)
            routes["svc:" + str(r["service"])] = {"state": state, "reason": why, "ts": int(ts * 1000) if isinstance(ts, (int, float)) else now}
        except Exception: continue
    for k, hp in {"core": CORE, "rte": RTE, "gateway": GW, "presence": PRES, "memory": MEM, "stt": STT, "tts": TTS, "voice": VOICE, "traits": TRAITS, "music": MUSIC}.items():
        h, _, pt = hp.partition(":")
        try: socket.create_connection((h, int(pt or 80)), 0.8).close(); routes["up:" + k] = {"state": "works", "reason": "tcp probe %s" % hp, "ts": now}
        except Exception as e: routes["up:" + k] = {"state": "no-data", "reason": "tcp down %s: %s" % (hp, str(e)[:60]), "ts": now}
    return self._j(200, {"ok": True, "ts": now, "routes": routes, "events": events})
'''
out='\n'.join((i+l if l.strip() else l) for l in meth.rstrip('\n').split('\n'))+'\n\n'
s=s[:m2.start()]+out+s[m2.start():]
dst=os.environ.get('K1X_OUT','/tmp/web_server.py.k1x')
open(dst,'w',encoding='utf-8').write(s)
import py_compile; py_compile.compile(dst,doraise=True); print('compile_ok',dst)
