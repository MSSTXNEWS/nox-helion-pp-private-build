import sys,re,hashlib,shutil,time,py_compile,os
W='/workspace/nox/web/pkg/server/web_server.py'
mode=sys.argv[1]; src=open(W,encoding='utf-8').read()
if '_k1v_voice_status' in src: print('ALREADY_PATCHED'); sys.exit(0)
METH='''    def _k1v_voice_status(self):
        # K1V: честный статус голосового тракта: файлы моделей, порты STT/TTS, квитанции smoke. Ничего не выдумывается.
        M = "/workspace/nox/models/"
        def have(rel): return os.path.exists(M + rel)
        def port(hp):
            try:
                h, _, pt = hp.partition(":"); s = socket.create_connection((h, int(pt)), 1.5); s.close(); return True
            except Exception: return False
        def rec(fn):
            try: return json.load(open("/workspace/nox/state/voice_smoke/" + fn, encoding="utf-8"))
            except Exception: return None
        sm = rec("smoke.json") or {}; tt = rec("tts_smoke.json") or {}
        st = {k: v.get("status") for k, v in (sm.get("tests") or {}).items()}
        comps = {
            "asr_gigaam_v3": {"files": have("voice/gigaam-v3/v3_e2e_rnnt_encoder.int8.onnx"), "smoke": st.get("asr_gigaam_v3")},
            "asr_faster_whisper_turbo": {"files": have("mx/faster-whisper-large-v3-turbo/model.bin"), "smoke": st.get("asr_fw_turbo")},
            "tts_kokoro": {"files": have("voice/kokoro-tts/onnx/model_quantized.onnx"), "smoke": tt.get("status"), "sha256": tt.get("sha256")},
            "vad_silero": {"files": have("voice/silero-vad/onnx")},
        }
        be = {"stt_port": port(STT), "tts_port": port(TTS)}
        ok_models = all(c["files"] for c in comps.values())
        status = "READY" if (ok_models and be["stt_port"]) else ("PARTIAL" if ok_models else "HOLD")
        return self._j(200, {"ok": True, "status": status, "components": comps, "backends": be,
                             "note": "status по файлам/портам/квитанциям; STT/TTS-порт закрыт => /v7/subtitles отвечает 503 HOLD", "ts": int(time.time())})

    def _k1v_subtitles(self, raw):
        # K1V: субтитры = транскрипция аудио через STT-бэкенд; нет бэкенда -> честный 503 HOLD (без имитации)
        try:
            h, _, pt = STT.partition(":"); s = socket.create_connection((h, int(pt)), 1.5); s.close()
        except Exception:
            return self._j(503, {"ok": False, "status": "HOLD", "error": "stt_backend_down", "detail": "STT %s недоступен; субтитры не подставляются" % STT})
        return __import__("stt_ingress_v1").transcribe(self, raw)

'''
a1='        if p == "/v7/health": return self._v7_health()\n'
a2='        if p == "/stt/transcribe": return __import__("stt_ingress_v1").transcribe(self,raw)\n'
a3='    def _v7_health(self):\n'
for a in (a1,a2,a3):
    assert src.count(a)==1,(a[:40],src.count(a))
n=src.replace(a1,'        if p == "/v7/voice/status": return self._k1v_voice_status()\n'+a1)
n=n.replace(a2,'        if p == "/v7/subtitles": return self._k1v_subtitles(raw)\n'+a2)
n=n.replace(a3,METH+a3)
tmp='/workspace/nox/state/k1v_ws_new.py'; open(tmp,'w',encoding='utf-8').write(n); py_compile.compile(tmp,doraise=True)
print('COMPILE_OK dry',len(src),'->',len(n))
if mode=='apply':
    exp=sys.argv[2]; cur=hashlib.sha256(open(W,'rb').read()).hexdigest()
    if cur!=exp: print('SHA_MISMATCH',cur); sys.exit(3)
    bk=W+'.bak_k1v_%d'%int(time.time()); shutil.copy2(W,bk); print('BACKUP',bk)
    open(W,'w',encoding='utf-8').write(n); py_compile.compile(W,doraise=True); print('APPLIED',hashlib.sha256(open(W,'rb').read()).hexdigest())
