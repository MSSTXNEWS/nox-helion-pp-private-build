#!/bin/bash
# NOX веб + АДАПТЕР протокола (веб ждёт /api/turn поток и /v7/*, мозг отвечает /chat). 0.0.0.0:8080. Идемпотентно.
cd /workspace/nox 2>/dev/null || exit 1
mkdir -p agent/out ops
# ПАРАМЕТРЫ (по умолчанию = прежнее поведение: ветка web-live, папка webserve, порт 8080). Ветку живого веба можно сменить файлом state/web_branch
# (его пишет deploy/nox_full_enable.sh после успешного smoke-теста редизайна; откат = записать туда web-live) либо env NOX_WEB_BRANCH/NOX_WEB_DIR/NOX_WEB_PORT (staging-порт).
PORT="${NOX_WEB_PORT:-8080}"; export NOX_WEB_PORT="$PORT"
WEB_BRANCH="${NOX_WEB_BRANCH:-}"; [ -z "$WEB_BRANCH" ] && [ "$PORT" = "8080" ] && [ -s state/web_branch ] && WEB_BRANCH=$(head -1 state/web_branch | tr -dc 'A-Za-z0-9._/-')
WEB_BRANCH="${WEB_BRANCH:-web-live}"
WEB_DIR="${NOX_WEB_DIR:-}"; [ -z "$WEB_DIR" ] && { [ "$WEB_BRANCH" = "web-live" ] && WEB_DIR=webserve || WEB_DIR="webserve_$(echo "$WEB_BRANCH" | tr '/' '_')"; }
echo "== обновляю веб ($WEB_BRANCH -> $WEB_DIR, порт $PORT) =="
if [ ! -d "$WEB_DIR/.git" ]; then
  git clone -q --depth 1 -b "$WEB_BRANCH" https://github.com/MSSTXNEWS/nox-helion-pp-private-build "$WEB_DIR" 2>&1 | tail -1
else
  git -C "$WEB_DIR" fetch -q --depth 1 origin "$WEB_BRANCH" 2>/dev/null && git -C "$WEB_DIR" reset -q --hard "origin/$WEB_BRANCH" 2>/dev/null
fi
WEBROOT=/workspace/nox/$WEB_DIR
[ -f "$WEBROOT/index.html" ] || WEBROOT="$WEBROOT/dist"
echo "WEBROOT=$WEBROOT ; index: $([ -f "$WEBROOT/index.html" ] && echo OK || echo MISSING)"
pkill -f "nox_web${PORT}.py" 2>/dev/null
[ "$PORT" = "8080" ] && pkill -f nox_web_proxy.py 2>/dev/null
fuser -k "${PORT}/tcp" 2>/dev/null
sleep 2
cat > "ops/nox_web${PORT}.py" <<'PY'
import os,sys,json,uuid,threading,http.server,socketserver,http.client,socket
WEBROOT=sys.argv[1]; PORT=int(os.environ.get("NOX_WEB_PORT","8080"))
RAZUM=("127.0.0.1",8790); STUDII=("127.0.0.1",8791)
BRAIN_T=float(os.environ.get("NOX_BRAIN_TIMEOUT","420"))   # глубокие режимы (Глубоко/Совет) отвечают одним JSON после всего каскада; 200с было впритык
STREAM=os.environ.get("NOX_STREAM","1")!="0"   # PERF-02: стрим от мозга (выкл -> один delta как раньше)
ACTIVE={}; ALOCK=threading.Lock()              # PERF-03: активные ходы rid -> cid (для /api/turn/stop)

def call_json(host,method,path,body=None,timeout=180):
    c=http.client.HTTPConnection(host[0],host[1],timeout=timeout)
    data=json.dumps(body).encode() if body is not None else None
    h={"Content-Type":"application/json"} if data else {}
    c.request(method,path,body=data,headers=h)
    r=c.getresponse(); raw=r.read()
    try: j=json.loads(raw.decode("utf-8") or "null")
    except Exception: j=None
    return r.status,j,raw

def depth_from(b):
    if isinstance(b.get("depth"),int): return b["depth"]
    m=(b.get("mode") or b.get("level") or b.get("glubina") or b.get("depth_label") or b.get("glubinaLabel") or (str(b["depth"]) if b.get("depth") is not None else "")).strip().lower()
    if m in ("instant","fast","мгновенно","0"): return 0
    if m in ("think","considered","обдуманно","1"): return 1   # БЫЛО потеряно -> уровень не передавался
    if m in ("deep","глубоко","2"): return 2
    if m in ("council","совет","3"): return 3
    return None  # auto -> мозг решит

def backend(path):
    for p in ("/voice","/studio","/legal","/media","/sensorium","/persona"):
        if path.startswith(p): return STUDII
    for p in ("/council","/svod","/canon","/memory","/reflex","/soznanie","/integration","/work","/status","/absorb","/topology","/abilities"):
        if path.startswith(p): return RAZUM
    return None

class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*a,**k): super().__init__(*a,directory=WEBROOT,**k)
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Headers","*")
        self.send_header("Access-Control-Allow-Methods","GET,POST,PUT,DELETE,OPTIONS")
    def _json(self,obj,code=200):
        d=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
        self._cors(); self.send_header("Content-Length",str(len(d))); self.end_headers(); self.wfile.write(d)
    def _ndjson_start(self):
        self.send_response(200); self.send_header("Content-Type","application/x-ndjson; charset=utf-8")
        self._cors(); self.send_header("Cache-Control","no-cache"); self.end_headers()
    def _emit(self,obj):
        try: self.wfile.write((json.dumps(obj,ensure_ascii=False)+"\n").encode()); self.wfile.flush()
        except Exception: pass
    def _read_body(self):
        try:
            n=int(self.headers.get("Content-Length",0) or 0); raw=self.rfile.read(n) if n else b""
            return json.loads(raw.decode("utf-8") or "{}")
        except Exception: return {}
    def _proxy(self,host):
        try:
            n=int(self.headers.get("Content-Length",0) or 0); body=self.rfile.read(n) if n else None
            c=http.client.HTTPConnection(host[0],host[1],timeout=180)
            hh={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","connection")}
            c.request(self.command,self.path,body=body,headers=hh)
            r=c.getresponse(); data=r.read()
            self.send_response(r.status)
            for k,v in r.getheaders():
                if k.lower() not in ("transfer-encoding","connection","content-length","access-control-allow-origin"): self.send_header(k,v)
            self._cors(); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        except Exception as e:
            self._json({"error":"backend down: %s"%str(e)[:140]},502)

    # ---------- АДАПТЕР: ход чата ----------
    def _turn(self):
        b=self._read_body()
        msg=b.get("message") or b.get("q") or b.get("text") or ""
        cid=b.get("conversation_id") or b.get("cid") or ""
        payload={"q":msg,"source":"owner"}
        d=depth_from(b)
        if d is not None: payload["depth"]=d
        rid=str(b.get("request_id") or b.get("rid") or b.get("turn_id") or uuid.uuid4().hex[:12])
        payload["id"]=rid
        with ALOCK: ACTIVE[rid]=cid
        try: return self._turn_run(payload,cid,rid)
        finally:
            with ALOCK: ACTIVE.pop(rid,None)

    def _stream_from_brain(self,payload,rid):
        """PERF-02: pipe-through NDJSON мозга -> браузер. True = ответ отдан (в т.ч. отмена/ошибка после начала);
        False = мозг ответил обычным JSON/потока нет -> вызывающий сам обработает (resp в self._brain_json)."""
        self._brain_json=None
        c=http.client.HTTPConnection(RAZUM[0],RAZUM[1],timeout=BRAIN_T)
        c.request("POST","/chat",body=json.dumps(dict(payload,stream=True)).encode(),headers={"Content-Type":"application/json"})
        r=c.getresponse()
        if "ndjson" not in (r.getheader("Content-Type") or ""):
            raw=r.read()
            try: self._brain_json=json.loads(raw.decode("utf-8") or "null")
            except Exception: self._brain_json=None
            c.close(); return False
        got=False
        try:
            while True:
                line=r.readline()
                if not line: break
                try: ev=json.loads(line.decode("utf-8"))
                except Exception: continue
                if ev.get("t")=="delta": got=True
                try:
                    self.wfile.write((json.dumps(ev,ensure_ascii=False)+"\n").encode()); self.wfile.flush()
                except Exception:   # браузер ушёл -> остановить генерацию в мозге
                    try: call_json(RAZUM,"POST","/chat/stop",{"id":rid},timeout=5)
                    except Exception: pass
                    return True
                if ev.get("t")=="done": return True
        except Exception as e:
            if not got and isinstance(e,(TimeoutError,socket.timeout)): raise   # таймаут: мозг ещё считает -> НЕ перезапускать ход вторым /chat
            if not got: return False   # ничего не отдали -> фолбэк на обычный путь
            self._emit({"t":"error","error":"поток мозга оборвался"}); self._emit({"t":"done","status":"error"}); return True
        finally: c.close()
        if got: self._emit({"t":"done","status":"ok"}); return True
        return False

    def _turn_run(self,payload,cid,rid):
        self._ndjson_start()
        self._emit({"t":"meta","cid":cid,"turn":"t1","model":"nox","rid":rid})
        if STREAM:
            try:
                if self._stream_from_brain(payload,rid): return
            except (TimeoutError,socket.timeout):
                self._emit({"t":"error","error":"мозг не ответил за %dс (каскад ещё считает); повтори или выбери «Обдуманно»"%int(BRAIN_T)})
                self._emit({"t":"done","status":"error"}); return
            except Exception: pass
            j0=getattr(self,"_brain_json",None)
            if isinstance(j0,dict):   # глубокий режим: мозг вернул обычный JSON -> один delta как раньше
                return self._finish_json(j0)
        try:
            st,j,raw=call_json(RAZUM,"POST","/chat",payload,timeout=BRAIN_T)
        except Exception as e:
            self._emit({"t":"error","error":"мозг недоступен: %s"%str(e)[:140]})
            self._emit({"t":"done","status":"error"}); return
        if not isinstance(j,dict):
            self._emit({"t":"error","error":"мозг вернул не JSON (%s)"%st})
            self._emit({"t":"done","status":"error"}); return
        self._finish_json(j)

    def _finish_json(self,j):
        if j.get("path")=="cancelled":
            self._emit({"t":"done","status":"cancelled","path":"cancelled"}); return
        final=j.get("final")
        if not final:
            self._emit({"t":"error","error":j.get("path") or "нет ответа (мозг: HOLD)"})
            self._emit({"t":"done","status":"error","path":j.get("path")}); return
        self._emit({"t":"delta","text":final})
        self._emit({"t":"done","status":"ok","final":final,"confidence":j.get("confidence"),
                    "path":j.get("path"),"advisors":j.get("advisors"),"stages":j.get("stages")})

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):
        p=self.path.split("?")[0]
        if p=="/v7/health" or p=="/health":
            try:
                st,j,raw=call_json(RAZUM,"GET","/health",None,timeout=15)
                return self._json(j if isinstance(j,dict) else {"ok":False},200 if j else 502)
            except Exception as e: return self._json({"ok":False,"error":str(e)[:120]},502)
        if p=="/v7/state":
            try:
                st,j,raw=call_json(RAZUM,"GET","/health",None,timeout=15)
                ok=bool(isinstance(j,dict) and j.get("ok"))
                return self._json({"ok":ok,"state":"ACTIVE" if ok else "HOLD","brain":(j or {}).get("brain")},200)
            except Exception: return self._json({"ok":False,"state":"HOLD"},200)
        if p.startswith("/api/conv"): return self._json({"messages":[]},200)
        if p.startswith("/v7/"): return self._json({"ok":True},200)
        be=backend(p)
        if be: return self._proxy(be)
        if "." not in p.rsplit("/",1)[-1] and not os.path.exists(WEBROOT+p): self.path="/index.html"
        return super().do_GET()

    def do_POST(self):
        p=self.path.split("?")[0]
        if p=="/api/turn": return self._turn()
        if p=="/api/turn/stop":   # PERF-03: дойти до мозга и выставить флаг отмены
            b=self._read_body(); rid=b.get("request_id") or b.get("rid") or b.get("turn_id"); cid=b.get("conversation_id") or b.get("cid")
            with ALOCK: rids=[rid] if rid else [r for r,c in ACTIVE.items() if not cid or c==cid]
            for r in rids:
                try: call_json(RAZUM,"POST","/chat/stop",{"id":r},timeout=5)
                except Exception: pass
            return self._json({"ok":True,"stopped":rids},200)
        if p=="/api/draft": return self._json({"draft":"","suggest":""},200)
        if p=="/api/feedback" or p=="/feedback":
            try:
                b=self._read_body(); call_json(RAZUM,"POST","/feedback",{"q":b.get("q",""),"answer":b.get("answer",""),"vote":b.get("vote"),"better":b.get("better"),"source":"web"},timeout=20)
            except Exception: pass
            return self._json({"ok":True},200)
        if p.startswith("/v7/"): return self._json({"ok":True},200)
        be=backend(p)
        if be: return self._proxy(be)
        return self._json({"error":"not found"},404)
    do_PUT=do_POST; do_DELETE=do_POST
    def log_message(self,*a): pass

socketserver.ThreadingTCPServer.allow_reuse_address=True
class S(socketserver.ThreadingTCPServer): daemon_threads=True
with S(("0.0.0.0",PORT),H) as s:
    print("NOX web+adapter on 0.0.0.0:%d root=%s (/api/turn->/chat, /v7/*)"%(PORT,WEBROOT),flush=True)
    s.serve_forever()
PY
nohup python3 "ops/nox_web${PORT}.py" "$WEBROOT" > "agent/out/nox_web${PORT}.log" 2>&1 &
sleep 3
echo "== РЕЗУЛЬТАТ $PORT =="; cat "agent/out/nox_web${PORT}.log"
echo "== проверка локально =="
curl -s -o /dev/null -w "GET / -> %{http_code}\n" -m6 http://127.0.0.1:$PORT/ 2>&1
curl -s -o /dev/null -w "GET /v7/health -> %{http_code}\n" -m10 http://127.0.0.1:$PORT/v7/health 2>&1
echo "POST /api/turn (привет):"
curl -s -m60 -H "Content-Type: application/json" -d '{"message":"привет","mode":"instant"}' http://127.0.0.1:$PORT/api/turn 2>&1 | head -c 600
echo; echo "DONE"
