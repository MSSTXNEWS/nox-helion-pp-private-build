#!/bin/bash
# Поднимает веб NOX + прокси к мозгу на внешнем порту Vast.ai и печатает рабочую ссылку.
cd /workspace/nox 2>/dev/null || exit 1
mkdir -p agent/out
echo "== обновляю веб (web-live) =="
if [ ! -d webserve/.git ]; then
  git clone -q --depth 1 -b web-live https://github.com/MSSTXNEWS/nox-helion-pp-private-build webserve 2>&1 | tail -1
else
  git -C webserve fetch -q --depth 1 origin web-live 2>/dev/null && git -C webserve reset -q --hard origin/web-live 2>/dev/null
fi
WEBROOT=/workspace/nox/webserve
[ -f "$WEBROOT/index.html" ] || WEBROOT="$WEBROOT/dist"
PUBIP="${PUBLIC_IPADDR:-}"
[ -z "$PUBIP" ] && PUBIP="$(curl -s -m6 https://ifconfig.me 2>/dev/null)"
[ -z "$PUBIP" ] && PUBIP="211.245.212.130"
echo "== открытые порты Vast.ai =="
env | grep -E '^VAST_TCP_PORT_' | sort || echo "(переменных VAST_TCP_PORT_ нет)"
pkill -f nox_web_proxy.py 2>/dev/null; sleep 1
cat > ops/nox_web_proxy.py <<'PY'
import os,sys,http.server,socketserver,http.client,urllib.parse
WEBROOT=sys.argv[1]; PUBIP=sys.argv[2]
RAZUM=("127.0.0.1",8790); STUDII=("127.0.0.1",8791); BODY=("127.0.0.1",8104)
# какие префиксы куда проксировать
def backend(path):
    for p in ("/voice","/studio","/legal","/media","/sensorium","/persona"):
        if path.startswith(p): return STUDII
    for p in ("/api","/v7","/chat","/turn","/council","/memory","/work","/integration","/canon","/health","/status","/soznanie","/reflex","/svod"):
        if path.startswith(p): return RAZUM
    return None
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**k): super().__init__(*a,directory=WEBROOT,**k)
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
                if k.lower() not in ("transfer-encoding","connection","content-length"): self.send_header(k,v)
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        except Exception as e:
            self.send_response(502); self.send_header("Content-Type","application/json"); self.end_headers()
            self.wfile.write(('{"error":"backend down: %s"}'%str(e)[:120]).encode())
        return True
    def do_GET(self):
        if self._proxy(): return
        # SPA: неизвестный путь без точки -> index.html
        p=self.path.split("?")[0]
        if "." not in p.rsplit("/",1)[-1] and not os.path.exists(WEBROOT+p): self.path="/index.html"
        return super().do_GET()
    def do_POST(self):
        if self._proxy(): return
        self.send_response(404); self.end_headers()
    do_PUT=do_POST; do_DELETE=do_POST
    def log_message(self,*a): pass
# выбрать внутренний порт, проброшенный наружу (кроме Jupyter 8888), иначе 8080
cands=[]
for k,v in os.environ.items():
    if k.startswith("VAST_TCP_PORT_"):
        try: inp=int(k.split("_")[-1]); exp=int(v)
        except: continue
        if inp not in (8888,22): cands.append((inp,exp))
cands.sort()
if cands: INT,EXT=cands[0]
else: INT,EXT=8080,None
socketserver.TCPServer.allow_reuse_address=True
with socketserver.TCPServer(("0.0.0.0",INT),H) as s:
    if EXT: print("URL: http://%s:%s  (служит внутр.порт %s, веб+чат)"%(PUBIP,EXT,INT),flush=True)
    else: print("URL: http://%s:%s  (нет проброшенного порта кроме Jupyter — добавь порт %s в Vast.ai, пока отдаю локально)"%(PUBIP,INT,INT),flush=True)
    s.serve_forever()
PY
nohup python3 ops/nox_web_proxy.py "$WEBROOT" "$PUBIP" > agent/out/nox_web_proxy.log 2>&1 &
sleep 3
echo "== РЕЗУЛЬТАТ =="
cat agent/out/nox_web_proxy.log
echo "=============="
echo "Если видишь строку URL — открывай её в браузере. Чат пойдёт в мозг NOX (:8790) и студии (:8791)."
