#!/bin/bash
# NOX веб + прокси к мозгу, жёстко на 0.0.0.0:8080 (для SSH -L 8080). Идемпотентно.
cd /workspace/nox 2>/dev/null || exit 1
mkdir -p agent/out ops
echo "== обновляю веб (web-live) =="
if [ ! -d webserve/.git ]; then
  git clone -q --depth 1 -b web-live https://github.com/MSSTXNEWS/nox-helion-pp-private-build webserve 2>&1 | tail -1
else
  git -C webserve fetch -q --depth 1 origin web-live 2>/dev/null && git -C webserve reset -q --hard origin/web-live 2>/dev/null
fi
WEBROOT=/workspace/nox/webserve
[ -f "$WEBROOT/index.html" ] || WEBROOT="$WEBROOT/dist"
echo "WEBROOT=$WEBROOT ; index: $([ -f "$WEBROOT/index.html" ] && echo OK || echo MISSING)"
pkill -f nox_web8080.py 2>/dev/null
pkill -f nox_web_proxy.py 2>/dev/null   # старый прокси serve_web_public мог занять 8080
fuser -k 8080/tcp 2>/dev/null           # освободить порт, если держит кто-то ещё
sleep 2
cat > ops/nox_web8080.py <<'PY'
import os,sys,http.server,socketserver,http.client
WEBROOT=sys.argv[1]; PORT=8080
RAZUM=("127.0.0.1",8790); STUDII=("127.0.0.1",8791)
def backend(path):
    for p in ("/voice","/studio","/legal","/media","/sensorium","/persona"):
        if path.startswith(p): return STUDII
    for p in ("/api","/v7","/chat","/turn","/council","/memory","/work","/integration","/canon","/health","/status","/soznanie","/reflex","/svod"):
        if path.startswith(p): return RAZUM
    return None
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**k): super().__init__(*a,directory=WEBROOT,**k)
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Headers","*")
        self.send_header("Access-Control-Allow-Methods","GET,POST,PUT,DELETE,OPTIONS")
        super().end_headers()
    def _proxy(self):
        be=backend(self.path.split("?")[0])
        if not be: return False
        try:
            ln=int(self.headers.get("Content-Length",0) or 0); body=self.rfile.read(ln) if ln else None
            c=http.client.HTTPConnection(be[0],be[1],timeout=180)
            h={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection")}
            c.request(self.command,self.path,body=body,headers=h)
            r=c.getresponse(); data=r.read()
            self.send_response(r.status)
            for k,v in r.getheaders():
                if k.lower() not in ("transfer-encoding","connection","content-length","access-control-allow-origin"): self.send_header(k,v)
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        except Exception as e:
            self.send_response(502); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(('{"error":"backend down: %s"}'%str(e)[:120]).encode())
        return True
    def do_OPTIONS(self):
        self.send_response(204); self.end_headers()
    def do_GET(self):
        if self._proxy(): return
        p=self.path.split("?")[0]
        if "." not in p.rsplit("/",1)[-1] and not os.path.exists(WEBROOT+p): self.path="/index.html"
        return super().do_GET()
    def do_POST(self):
        if self._proxy(): return
        self.send_response(404); self.end_headers()
    do_PUT=do_POST; do_DELETE=do_POST
    def log_message(self,*a): pass
socketserver.TCPServer.allow_reuse_address=True
with socketserver.TCPServer(("0.0.0.0",PORT),H) as s:
    print("NOX web+chat on 0.0.0.0:%d root=%s"%(PORT,WEBROOT),flush=True)
    s.serve_forever()
PY
nohup python3 ops/nox_web8080.py "$WEBROOT" > agent/out/nox_web8080.log 2>&1 &
sleep 3
echo "== РЕЗУЛЬТАТ 8080 =="; cat agent/out/nox_web8080.log
echo "== проверка локально =="
curl -s -o /dev/null -w "GET / -> %{http_code}\n" -m5 http://127.0.0.1:8080/ 2>&1
curl -s -o /dev/null -w "GET /health -> %{http_code}\n" -m8 http://127.0.0.1:8080/health 2>&1
echo "DONE"
