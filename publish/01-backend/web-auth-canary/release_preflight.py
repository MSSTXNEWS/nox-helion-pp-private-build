"""Read-only release preflight plus one isolated, nonpersonal live-chat smoke turn."""
import argparse, contextlib, http.client, http.server, json, os, secrets, threading
from web_bridge_guarded import handler

def request(port,path,method="GET",body=None,token=None,timeout=8):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=timeout)
    headers={"Content-Type":"application/json"}
    if token: headers["Authorization"]="Bearer "+token
    try:
        c.request(method,path,body=json.dumps(body).encode() if body is not None else None,headers=headers)
        r=c.getresponse()
        return r.status,r.read(262145)
    except (OSError,http.client.HTTPException):
        return 0,b""
    finally:
        c.close()

def unpack(raw):
    try:
        value=json.loads(raw)
        return value if isinstance(value,dict) and len(raw)<=262144 else {}
    except (TypeError,ValueError,RecursionError):
        return {}

@contextlib.contextmanager
def serve(cls):
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),cls) as server:
        th=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.05},daemon=True)
        th.start()
        try: yield server.server_port
        finally: server.shutdown();th.join(timeout=3)

def check(front,back):
    status,_=request(front,"/")
    if status!=200:
        print("VERIFY existing_web_index HOLD")
        return 61
    status,raw=request(back,"/health")
    current=unpack(raw)
    if status!=200 or current.get("ok") is not True:
        print("VERIFY existing_razum_health HOLD")
        return 62
    print("VERIFY existing_web_and_razum PASS")
    tok=secrets.token_urlsafe(34)
    with serve(handler("http://127.0.0.1:"+str(back))) as port:
        unauth,_=request(port,"/api/turn","POST",{"message":"fixture"})
        if unauth!=401:
            print("VERIFY guarded_no_bearer HOLD")
            return 63
        status,body=request(port,"/api/turn","POST",
                            {"message":"Ответь одним словом: проверка","session":"release-canary-"+secrets.token_hex(8),"depth":0},
                            token=tok,timeout=45)
    data=unpack(body)
    final=data.get("final")
    if status!=200 or not isinstance(final,str) or not final.strip() or str(data.get("path","")).upper().startswith("HOLD"):
        print("VERIFY candidate_to_live_model HOLD")
        return 64
    print("VERIFY candidate_to_live_model PASS")
    # This proves the guarded bridge reaches the live model. It is not proof
    # that the owner's browser actually has a protected session and bearer.
    print("VERIFY owner_browser_auth NOT_RUN")
    print("PRODUCTION_SWITCH=HOLD")
    return 65

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--front",type=int,default=8080)
    p.add_argument("--back",type=int,default=8790)
    a=p.parse_args()
    raise SystemExit(check(a.front,a.back))
