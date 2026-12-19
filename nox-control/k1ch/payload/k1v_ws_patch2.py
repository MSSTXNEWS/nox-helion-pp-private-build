import sys,hashlib,shutil,time,py_compile
W='/workspace/nox/web/pkg/server/web_server.py'; mode=sys.argv[1]; src=open(W,encoding='utf-8').read()
if 'K1V2' in src: print('ALREADY_PATCHED2'); sys.exit(0)
old='        return __import__("stt_ingress_v1").transcribe(self, raw)\n'
new='        # K1V2: субтитры = прокси на nox_stt_v1 (GigaAM-v3 CPU, :8093 /transcribe)\n        return self._proxy("POST", "/transcribe", raw, STT, "STT (%s)" % STT, self.headers.get("Content-Type"))\n'
assert src.count(old)==1,src.count(old)
n=src.replace(old,new); tmp='/workspace/nox/state/k1v_ws_new2.py'; open(tmp,'w',encoding='utf-8').write(n); py_compile.compile(tmp,doraise=True); print('COMPILE_OK')
if mode=='apply':
    bk=W+'.bak_k1v2_%d'%int(time.time()); shutil.copy2(W,bk); print('BACKUP',bk); open(W,'w',encoding='utf-8').write(n); py_compile.compile(W,doraise=True)
    print('APPLIED',hashlib.sha256(open(W,'rb').read()).hexdigest())
