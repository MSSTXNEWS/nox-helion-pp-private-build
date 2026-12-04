"""Opt-in loopback bridge; caller must present its own write-scoped bearer."""
import http.server, ipaddress, json, os, re, urllib.error, urllib.request
from urllib.parse import urlsplit

MAX_IN=64*1024
MAX_OUT=2*1024*1024
TOKEN=re.compile(r"Bearer [A-Za-z0-9._~-]{32,128}",re.IGNORECASE | re.ASCII)

def loopback(host):
    try:
        return bool(ipaddress.ip_address(host).is_loopback)
    except (ValueError,TypeError):
        return False

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def handler(upstream):
    u=urlsplit(upstream)
    if (u.scheme!="http" or not loopback(u.hostname) or u.username is not None
        or u.password is not None or not u.port or u.path not in ("","/")
        or u.query or u.fragment):
        raise ValueError("loopback upstream with explicit port required")
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    target=upstream.rstrip("/")+"/chat"
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self,*_): pass
        def reply(self,code,body):
            start=json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
            self.close_connection=True
            self.send_response(code)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(start)))
            self.end_headers()
            self.wfile.write(start)
        def do_GET(self):
            if self.path=="/health" and loopback(self.client_address[0]):
                return self.reply(200,{"ok":True,"mode":"guarded-passthrough"})
            return self.reply(404,{"error":"not found"})
        def do_POST(self):
            if self.path!="/api/turn" or not loopback(self.client_address[0]):
                return self.reply(404,{"error":"not found"})
            auth=self.headers.get_all("Authorization",[])
            if len(auth)!=1 or TOKEN.fullmatch(auth[0]) is None:
                return self.reply(401,{"error":"unauthorized"})
            if self.headers.get("Transfer-Encoding") is not None:
                return self.reply(400,{"error":"invalid framing"})
            lengths=self.headers.get_all("Content-Length",[])
            if len(lengths)!=1 or re.fullmatch(r"[0-9]{1,6}",lengths[0]) is None:
                return self.reply(400,{"error":"invalid framing"})
            n=int(lengths[0])
            if not 0<n<=MAX_IN:
                return self.reply(413,{"error":"body too large or empty"})
            try:
                payload=json.loads(self.rfile.read(n))
                if not isinstance(payload,dict):
                    raise ValueError()
                q=payload.get("message") or payload.get("q") or payload.get("text")
                session=payload.get("session")
                depth=payload.get("depth")
                if not isinstance(q,str) or not q.strip():
                    raise ValueError()
                if session is not None and (not isinstance(session,str) or len(session)>160):
                    raise ValueError()
                if depth is not None and (type(depth) is not int or not 0<=depth<=10):
                    raise ValueError()
                data=json.dumps(dict(q=q,source="web",session=session,depth=depth),allow_nan=False).encode()
            except (ValueError,TypeError,UnicodeError,RecursionError):
                return self.reply(400,{"error":"bad json or parameters"})
            req=urllib.request.Request(target,data=data,headers={"Content-Type":"application/json","Authorization":auth[0]})
            try:
                with opener.open(req,timeout=120) as r:
                    blob=r.read(MAX_OUT+1)
                    if len(blob)>MAX_OUT:
                        raise ValueError()
                    got=json.loads(blob,parse_constant=lambda _:(x for x in ()).throw(ValueError()))
                if not isinstance(got,dict):
                    raise ValueError()
            except urllib.error.HTTPError as e:
                if e.code in (401,403,429):
                    return self.reply(e.code,{"error":{401:"unauthorized",403:"insufficient_scope",429:"rate_limited"}[e.code]})
                return self.reply(503,{"path":"HOLD:razum-down","final":None,"reply":None})
            except (OSError,ValueError,TypeError,RecursionError):
                return self.reply(503,{"path":"HOLD:razum-down","final":None,"reply":None})
            got["reply"]=got.get("final")
            got["session"]=session
            return self.reply(200,got)
    return H

if __name__=="__main__":
    if os.environ.get("NOX_WEB_GUARDED_CANARY")!="1":
        raise SystemExit("guarded candidate requires explicit opt-in")
    h=handler(os.environ.get("NOX_RAZUM_URL",""))
    with http.server.ThreadingHTTPServer(("127.0.0.1",int(os.environ.get("NOX_WEB_PORT","18780"))),h) as srv:
        srv.serve_forever()
