"""Loopback-only guarded lane for the live Razum, with no change to legacy ingress."""
import argparse, hmac, http.client, http.server, json, os, re, secrets, stat
from pathlib import Path
from web_bridge_guarded import handler

KEY=Path("/workspace/nox/state/exec3_protected_live/owner.token")
def read_key(p):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        meta=os.fstat(f.fileno())
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid!=os.geteuid() or meta.st_mode&0o077:
            raise ValueError("private owner key required")
        d=f.read(130).strip()
    if not re.fullmatch(rb"[A-Za-z0-9._~-]{32,128}",d):
        raise ValueError("invalid owner key")
    return d.decode("ascii")

def protected(upstream, token):
    base=handler(upstream)
    expected=("Bearer "+token).encode()
    class Owner(base):
        def setup(self):
            self.request.settimeout(8)
            super().setup()
        def do_POST(self):
            keys=self.headers.get_all("Authorization",[])
            ok=len(keys)==1 and len(keys[0])<140 and hmac.compare_digest(keys[0].encode("utf-8"),expected)
            if not ok: return self.reply(401,{"error":"unauthorized"})
            return super().do_POST()
    return Owner

def request(port,path,body=None,token=None,seconds=6):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=seconds)
    headers={"Content-Type":"application/json"}
    if token: headers["Authorization"]="Bearer "+token
    try:
        c.request("POST" if body is not None else "GET",path,body=json.dumps(body).encode() if body is not None else None,headers=headers)
        r=c.getresponse()
        return r.status,r.read(262145)
    except (OSError,http.client.HTTPException):
        return 0,b""
    finally:
        c.close()

def ok(port,path):
    status, data=request(port,path)
    try: return status==200 and json.loads(data).get("ok") is True
    except (ValueError,TypeError,AttributeError): return False

def verify(port,token,front=8080):
    if request(front,"/")[0]!=200 or not ok(port,"/health"):
        print("VERIFY existing_entry_or_sidecar HOLD"); return 71
    test={"message":"Ответь одним словом: проверка","session":"owner-lane-smoke-"+secrets.token_hex(8),"depth":0}
    gone,_=request(port,"/api/turn",test)
    wrong,_=request(port,"/api/turn",test,secrets.token_urlsafe(34))
    if gone!=401 or wrong!=401:
        print("VERIFY owner_auth_denials HOLD"); return 72
    code,data=request(port,"/api/turn",test,token,seconds=55)
    try:
        j=json.loads(data)
        ans=j.get("final")
        good=code==200 and isinstance(ans,str) and bool(ans.strip()) and not str(j.get("path","")).upper().startswith("HOLD")
    except (ValueError,TypeError,AttributeError):
        good=False
    if not good:
        print("VERIFY authenticated_live_chat HOLD"); return 73
    if request(front,"/")[0]!=200:
        print("VERIFY existing_entry_after HOLD"); return 74
    print("VERIFY authenticated_live_chat PASS legacy_entry_unchanged=true")
    return 0

def main():
    p=argparse.ArgumentParser()
    mg=p.add_mutually_exclusive_group(required=True)
    mg.add_argument("--serve",action="store_true");mg.add_argument("--verify",action="store_true")
    args=p.parse_args()
    key=read_key(KEY)
    if args.verify:
        return verify(18780,key)
    with http.server.ThreadingHTTPServer(("127.0.0.1",18780),protected("http://127.0.0.1:8790",key)) as srv:
        srv.serve_forever()

if __name__=="__main__":
    raise SystemExit(main())
