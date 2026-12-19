import re,sys,shutil,time,hashlib,py_compile,subprocess
W='/workspace/nox/web/pkg/server/web_server.py'
s=open(W,encoding='utf-8').read()
if '_g_extra' in s: print('already'); sys.exit(0)
dry = len(sys.argv)>1 and sys.argv[1]=='dry'
a=re.search(r'^( +)if p == "/v7/graphics/submit":\n +return self\._canon_graphic_submit\(raw\)\n',s,re.M)
b=re.search(r'^( +)def _canon_graphic_status\(self\):',s,re.M)
if not a or not b: print('ANCHOR_MISSING',bool(a),bool(b)); sys.exit(2)
ind=a.group(1)
route=ind+'if p in ("/v7/graphics/flow","/v7/graphics/upscale","/v7/graphics/segment"):\n'+ind+'    return self._g_extra(p)  # k1g: honest HOLD until backend+moderation gate wired\n'
meth='''    def _g_extra(self, p):
        import urllib.request as _u, os as _o
        name = p.rsplit("/", 1)[-1]
        up = False
        try:
            up = _u.urlopen("http://127.0.0.1:8188/system_stats", timeout=2).status == 200
        except Exception:
            pass
        w = {"upscale": "/workspace/nox/models/vision/real-esrgan", "segment": "/workspace/nox/models/vision/sam2.1-hiera-tiny"}.get(name)
        reason = ("moderation_gate_for_graph_prompts_not_wired; no_vae_for_flux" if name == "flow" else "runtime_not_served")
        return self._j(503, {"ok": False, "status": "HOLD", "route": name, "comfyui_up": up,
                             "weights_present": bool(w and _o.path.isdir(w)), "reason": reason})

'''
n=s[:a.start()]+route+s[a.start():b.start()]+meth+s[b.start():]
print('md5_before',hashlib.md5(s.encode()).hexdigest())
tmp='/tmp/k1g_web_server_new.py'; open(tmp,'w',encoding='utf-8').write(n)
py_compile.compile(tmp,doraise=True,cfile='/tmp/k1g_ws.pyc'); print('compile_ok')
if dry: print('DRY_OK'); sys.exit(0)
bk=W+'.bak_k1g_%d'%int(time.time()); shutil.copy2(W,bk); print('backup',bk)
open(W,'w',encoding='utf-8').write(n); py_compile.compile(W,doraise=True,cfile='/tmp/k1g_ws2.pyc'); print('written')
