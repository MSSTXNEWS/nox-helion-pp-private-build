"""Two real loopback listeners, fixture downstream using the candidate's OwnerGuard."""
from contextlib import contextmanager
import hashlib, http.client, http.server, json, secrets, threading, unittest
from nox_owner_guard import OwnerGuard, required_scope
from web_bridge_guarded import handler

@contextmanager
def serve(cls):
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),cls)
    th=threading.Thread(target=server.serve_forever,kwargs={"poll_interval":0.01},daemon=True)
    th.start()
    try: yield server.server_port
    finally:
        server.shutdown(); server.server_close(); th.join()

def post(port,token=None,p=None):
    connection=http.client.HTTPConnection("127.0.0.1",port,timeout=5)
    headers={"Content-Type":"application/json"}
    if token: headers["Authorization"]="Bearer "+token
    try:
        connection.request("POST","/api/turn",json.dumps(p if p is not None else {"message":"hello","session":"fixture"}),headers=headers)
        r=connection.getresponse()
        return r.status,json.loads(r.read())
    finally: connection.close()

class Smoke(unittest.TestCase):
    def test_real_guarded_roundtrip(self):
        write,read=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
        guard=OwnerGuard([{"sha256":hashlib.sha256(t.encode()).hexdigest(),"principal":key,"scope":key}
                          for key,t in (("write",write),("read",read))])
        calls=[]
        class Up(http.server.BaseHTTPRequestHandler):
            def log_message(self,*_): pass
            def do_POST(self):
                status=guard.verify(self.headers,required_scope(self.command,self.path))
                out={}
                if status==200:
                    inp=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                    calls.append(inp)
                    out={"final":"echo: "+inp["q"]}
                self.send_response(status);self.end_headers();self.wfile.write(json.dumps(out).encode())
        with serve(Up) as u,serve(handler("http://127.0.0.1:"+str(u))) as p:
            self.assertEqual(post(p)[0],401)
            self.assertEqual(post(p,secrets.token_urlsafe(32))[0],401)
            self.assertEqual(post(p,read)[0],403)
            self.assertEqual(post(p,write,[])[0],400)
            self.assertEqual(post(p,write)[1]["reply"],"echo: hello")
            self.assertEqual(post(p,write,{"q":"next","source":"owner","session":"fixture"})[1]["reply"],"echo: next")
            self.assertEqual([x["source"] for x in calls],["web","web"])
        self.assertEqual(len(calls),2)

    def test_redirect_never_forwards_auth(self):
        token=secrets.token_urlsafe(32)
        hits=[]
        class Sink(http.server.BaseHTTPRequestHandler):
            def log_message(self,*_): pass
            def do_GET(self): hits.append(self.headers.get("Authorization"));self.send_error(403)
            do_POST=do_GET
        with serve(Sink) as sink:
            class Hop(http.server.BaseHTTPRequestHandler):
                def log_message(self,*_): pass
                def do_POST(self):
                    self.send_response(307);self.send_header("Location","http://127.0.0.1:"+str(sink));self.end_headers()
            with serve(Hop) as ub,serve(handler("http://127.0.0.1:"+str(ub))) as p:
                self.assertEqual(post(p,token)[0],503)
        self.assertEqual(hits,[])

    def test_upstream_pin(self):
        for addr in ("http://example.test:80","http://u:p@127.0.0.1:80","http://127.0.0.1:80/extra","http://127.0.0.1","https://127.0.0.1:443"):
            with self.assertRaises(ValueError): handler(addr)
