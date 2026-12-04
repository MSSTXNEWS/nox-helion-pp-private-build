"""One fixed loopback inference call through the exact isolated Exec3 runtime."""
import argparse
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import tempfile
import threading
import time

sys.path.insert(0,str(Path(__file__).resolve().parent / "harness"))
from candidate_fixture_harness import execute

REV = "ce22614dcebf64ae2cf486088a072ecb6e217243"
PATH = "/v1/chat/completions"
MAX = 65536

def bounded_payload(raw):
    obj = json.loads(raw)
    if type(obj) is not dict or obj.get("stream") is not True:
        raise ValueError("stream must be requested")
    messages = obj.get("messages")
    if type(messages) is not list or not 1 <= len(messages) <= 8:
        raise ValueError("unexpected messages")
    for m in messages:
        if (type(m) is not dict or m.get("role") not in ("system", "user", "assistant")
                or type(m.get("content")) is not str or len(m["content"]) > 16000):
            raise ValueError("unexpected content")
    match = re.fullmatch(r"Служебная проверка: выведи только число ([0-9]{6})\.", messages[-1]["content"])
    if messages[-1]["role"] != "user" or not match:
        raise ValueError("not a synthetic challenge")
    return {"messages":messages, "stream":True, "max_tokens":24, "temperature":0,
            "cache_prompt":False, "chat_template_kwargs":{"enable_thinking":False}}

def run(stage, *, fixture_port=None):
    used = threading.Event()
    real = threading.Event()

    class Relay(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != PATH or self.headers.get("Transfer-Encoding") is not None:
                return self.send_error(404)
            try:
                sizes = self.headers.get_all("Content-Length",[])
                if len(sizes) != 1 or not re.fullmatch(r"[1-9][0-9]{0,4}",sizes[0]) or int(sizes[0]) > MAX:
                    raise ValueError()
                self.connection.settimeout(4)
                payload = bounded_payload(self.rfile.read(int(sizes[0])))
            except (OSError, ValueError):
                return self.send_error(400)
            with lock:
                if used.is_set():
                    return self.send_error(429)
                used.set()
            c = http.client.HTTPConnection("127.0.0.1",8104 if fixture_port is None else fixture_port,timeout=12)
            begin, total, delta = time.monotonic(), 0, False
            try:
                c.request("POST",PATH,json.dumps(payload).encode(),
                          {"Content-Type":"application/json","Accept":"text/event-stream","Connection":"close"})
                r=c.getresponse()
                if r.status != 200 or r.getheader("Content-Type","").split(";")[0].strip().lower()!="text/event-stream":
                    return self.send_error(502)
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.end_headers()
                while time.monotonic()-begin < 24:
                    line=r.readline(16385)
                    total+=len(line)
                    if not line or len(line)>16384 or total>MAX:
                        break
                    if line.startswith(b"data:"):
                        event=line[5:].strip()
                        if event==b"[DONE]":
                            if delta: real.set()
                            self.wfile.write(line+b"\n")
                            self.wfile.flush()
                            break
                        p=json.loads(event)
                        delta |= any(isinstance(i.get("delta",{}).get("content"),str) and
                                     bool(i["delta"]["content"].strip()) for i in p.get("choices",[]))
                    self.wfile.write(line)
                    self.wfile.flush()
            except (OSError, ValueError, AttributeError, TypeError, http.client.HTTPException):
                pass
            finally:
                c.close()

    lock=threading.Lock()
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in stage.glob("*.py")}
    if len(files)!=69 or "razum_service.py" not in files:
        return {"result":"NOT_RUN","reason":"unexpected_runtime_inventory"}
    with tempfile.TemporaryDirectory() as work, ThreadingHTTPServer(("127.0.0.1",0),Relay) as relay:
        root=Path(work)
        origin=f"http://127.0.0.1:{relay.server_port}"
        topology=root/"nox_topology.json"
        topology.write_text(json.dumps({"body":{"url":origin,"status":"up","via":"direct","kind":"resident"}}))
        manifest=root/"pins.json"
        manifest.write_text(json.dumps({"revision":REV,"files":files}))
        t=threading.Thread(target=relay.serve_forever,daemon=True)
        t.start()
        try:
            check=execute(stage,manifest,REV,files["razum_service.py"],topology,origin,start_timeout=10,turn_timeout=25)
        finally:
            relay.shutdown()
            t.join(timeout=3)
        return {"result":("PASS_ONE_LIVE_TURN" if fixture_port is None else "PASS_FIXTURE_ONLY")
                         if check["fixture_runtime"]=="PASS" and real.is_set() else "HOLD",
                "source_revision":REV,"runtime_sha256":files["razum_service.py"],
                "upstream_calls":int(used.is_set()),"upstream_stream_complete":real.is_set(),
                "candidate_check":check["reason"],"production_changed":False,
                "full_release_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",type=Path)
    a=p.parse_args()
    verdict=run(a.stage.resolve())
    print(json.dumps(verdict,sort_keys=True))
    return 0 if verdict["result"]=="PASS_ONE_LIVE_TURN" else 76

if __name__=="__main__":
    raise SystemExit(main())
