import re,sys,shutil,time,hashlib,py_compile,json,base64,os
W=os.environ.get('K1G_WS','/workspace/nox/web/pkg/server/web_server.py')
s=open(W,encoding='utf-8').read()
if '_g_file' in s: print('already'); sys.exit(0)
dry=len(sys.argv)>1 and sys.argv[1]=='dry'
r1=re.search(r'^( +)if p in \("/v7/graphics/flow","/v7/graphics/upscale","/v7/graphics/segment"\):\n +return self\._g_extra\(p\)[^\n]*\n',s,re.M)
m1=re.search(r'^    def _g_extra\(self, p\):.*?(?=^    def _canon_graphic_status)',s,re.M|re.S)
g=re.search(r'^( +)if p == "/v7/graphics/status":\n',s,re.M)
if not (r1 and m1 and g): print('ANCHOR_MISSING',bool(r1),bool(m1),bool(g)); sys.exit(2)
ind=r1.group(1)
route=ind+'if p in ("/v7/graphics/flow","/v7/graphics/upscale","/v7/graphics/segment","/v7/music/stems","/v7/video/render","/v7/video/upload"):\n'+ind+'    return self._g_extra(p, raw)  # k1g: media service :8510 (guard on images); flow stays HOLD\n'
getr=g.group(1)+'if p.startswith("/v7/media/file/"):\n'+g.group(1)+'    return self._g_file(p.rsplit("/", 1)[-1])\n'
meth='''    def _g_extra(self, p, raw):
        import urllib.request as _u, urllib.error as _e, json as _js, os as _o
        if p == "/v7/graphics/flow":
            up = False
            try:
                up = _u.urlopen("http://127.0.0.1:8188/system_stats", timeout=2).status == 200
            except Exception:
                pass
            return self._j(503, {"ok": False, "status": "HOLD", "route": "flow", "comfyui_up": up,
                                 "reason": "graph_prompt_moderation_gate_not_wired; no_vae_for_flux"})
        mp = {"/v7/graphics/upscale": "/upscale", "/v7/graphics/segment": "/segment", "/v7/music/stems": "/stems",
              "/v7/video/render": "/video", "/v7/video/upload": "/upload"}
        qs = self.path[len(self.path.split("?")[0]):]
        try:
            rq = _u.Request("http://127.0.0.1:8510" + mp[p] + qs, data=(raw or b"{}"), headers={"Content-Type": "application/json"})
            with _u.urlopen(rq, timeout=240) as r:
                code, body = r.status, r.read()
        except _e.HTTPError as e:
            code, body = e.code, e.read()
        except Exception:
            return self._j(503, {"ok": False, "status": "HOLD", "reason": "media_service_down"})
        try:
            return self._j(code, _js.loads(body))
        except ValueError:
            return self._j(502, {"ok": False, "status": "ERROR", "reason": "bad_media_reply"})

    def _g_file(self, name):
        import urllib.request as _u, re as _r
        if not _r.fullmatch(r"[A-Za-z0-9_.-]{1,90}", name):
            return self._j(404, {"error": "not found"})
        try:
            with _u.urlopen("http://127.0.0.1:8510/file/" + name, timeout=20) as r:
                b = r.read(120 * 1048576)
        except Exception:
            return self._j(404, {"error": "not found"})
        ct = {"png": "image/png", "wav": "audio/wav", "mp4": "video/mp4"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
        return self._send(200, b, ct)

'''
n=s[:g.start()]+getr+s[g.start():]
# recompute offsets by sequential replacement on text
n=s.replace(g.group(0),getr+g.group(0),1).replace(r1.group(0),route,1).replace(m1.group(0),meth,1)
print('md5_before',hashlib.md5(s.encode()).hexdigest())
tmp='/tmp/k1g_ws_new2.py'; open(tmp,'w',encoding='utf-8').write(n)
py_compile.compile(tmp,doraise=True,cfile='/tmp/k1g_ws3.pyc'); print('compile_ok')
if dry:
    # functional test of the new method in isolation against the real media service
    import ast
    t=ast.parse(n); src=None
    for nd in ast.walk(t):
        if isinstance(nd,ast.ClassDef):
            fs=[f for f in nd.body if isinstance(f,ast.FunctionDef) and f.name=='_g_extra']
            if fs: src=ast.get_source_segment(n,fs[0])
    import textwrap
    class D:
        path='/v7/graphics/segment'
        def _j(self,c,o): self.out=(c,o); return c
    ns={}; exec('class T:\n    '+src,ns); T=ns['T']
    class X(T,D): pass
    x=X(); img=base64.b64encode(open('/workspace/nox/ComfyUI/input/example.png','rb').read()).decode()
    x._g_extra('/v7/graphics/segment',json.dumps({'image_b64':img}).encode()); print('seg',x.out[0],{k:x.out[1].get(k) for k in('status','sha256','iou')})
    x._g_extra('/v7/graphics/flow',b'{}'); print('flow',x.out[0],x.out[1].get('status'))
    print('DRY_OK'); sys.exit(0)
bk=W+'.bak_k1g_%d'%int(time.time()); shutil.copy2(W,bk); print('backup',bk)
open(W,'w',encoding='utf-8').write(n); py_compile.compile(W,doraise=True,cfile='/tmp/k1g_ws4.pyc'); print('written')
