# NOX STT v1: GigaAM-v3 e2e RNNT (onnx-asr, CPU). 127.0.0.1:8093. GET /health, POST /transcribe (raw audio body, любой формат ffmpeg)
import json,os,subprocess,tempfile,threading,time,hashlib,wave
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
MP='/workspace/nox/models/voice/gigaam-v3'; PORT=int(os.environ.get('NOX_STT_PORT','8093')); MAXB=25*1024*1024; MAXS=40.0
import onnx_asr
M=onnx_asr.load_model('gigaam-v3-e2e-rnnt',MP,providers=['CPUExecutionProvider']); LOCK=threading.Lock(); T0=time.time(); N=[0]
class H(BaseHTTPRequestHandler):
    server_version='NOXSTT/1'
    def log_message(self,*a): pass
    def j(self,c,o):
        b=json.dumps(o,ensure_ascii=False).encode(); self.send_response(c); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.split('?')[0] in ('/health','/ready'): return self.j(200,{'ok':True,'service':'nox_stt_v1','model':'gigaam-v3-e2e-rnnt','device':'cpu','uptime':int(time.time()-T0),'served':N[0]})
        self.j(404,{'ok':False,'error':'not_found'})
    def do_POST(self):
        if self.path.split('?')[0]!='/transcribe': return self.j(404,{'ok':False,'error':'not_found'})
        try: n=int(self.headers.get('Content-Length','0'))
        except ValueError: n=0
        if n<44 or n>MAXB: return self.j(413,{'ok':False,'error':'bad_size'})
        raw=self.rfile.read(n); fd,src=tempfile.mkstemp(suffix='.in'); os.close(fd); dst=src+'.wav'
        try:
            open(src,'wb').write(raw)
            r=subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-ar','16000','-ac','1','-f','wav',dst],capture_output=True,timeout=60)
            if r.returncode!=0 or not os.path.exists(dst): return self.j(415,{'ok':False,'error':'undecodable_audio'})
            w=wave.open(dst); d=w.getnframes()/w.getframerate(); w.close()
            if d>MAXS: return self.j(413,{'ok':False,'error':'too_long','max_sec':MAXS,'sec':round(d,1)})
            with LOCK: t=time.time(); txt=M.recognize(dst); ms=int((time.time()-t)*1000)
            N[0]+=1; txt=(txt or '').strip()
            self.j(200,{'ok':True,'model':'gigaam-v3-e2e-rnnt','text':txt,'duration_sec':round(d,2),'infer_ms':ms,'input_sha256':hashlib.sha256(raw).hexdigest(),
              'subtitles':[{'start':0.0,'end':round(d,2),'text':txt}] if txt else [],'note':'одна реплика на весь клип, пословных таймингов нет'})
        except Exception as e: self.j(500,{'ok':False,'error':repr(e)[:200]})
        finally:
            for p in (src,dst):
                try: os.remove(p)
                except OSError: pass
ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
