import json
import re
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import unittest

from live_probe import bounded_payload,run

class ProbeTest(unittest.TestCase):
    def test_bounds_and_rejects_nonfixture_messages(self):
        def payload(q):
            return json.dumps({"messages":[{"role":"user","content":q}],
                               "stream":True,"max_tokens":900,"model":"untrusted"}).encode()
        got=bounded_payload(payload("Служебная проверка: выведи только число 123456."))
        self.assertEqual(got["max_tokens"],24)
        self.assertNotIn("model",got)
        with self.assertRaises(ValueError):
            bounded_payload(payload("обычный чат"))

    def test_exact_runtime_reaches_one_fixture_stream(self):
        from pathlib import Path
        import os
        stage=os.environ.get("TEST_NOX_STAGE")
        if not stage:
            self.skipTest("local pinned stage not supplied")
        calls=[]
        class Model(BaseHTTPRequestHandler):
            def log_message(self,*_): pass
            def do_POST(self):
                self.server.ok=False
                data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                nonce=re.search(r"[0-9]{6}",data["messages"][-1]["content"]).group()
                calls.append((nonce,data["max_tokens"],self.path))
                self.send_response(200)
                self.send_header("Content-Type","text/event-stream")
                self.end_headers()
                event={"choices":[{"delta":{"content":nonce}}]}
                self.wfile.write(("data: "+json.dumps(event)+"\n\ndata: [DONE]\n\n").encode())
                self.server.ok=True
        with ThreadingHTTPServer(("127.0.0.1",0),Model) as server:
            task=threading.Thread(target=server.serve_forever,daemon=True)
            task.start()
            try:
                result=run(Path(stage),fixture_port=server.server_port)
                self.assertEqual(result["result"],"PASS_FIXTURE_ONLY",result)
                self.assertTrue(server.ok)
                self.assertEqual(len(calls),1)
                self.assertEqual(calls[0][1:],(24,"/v1/chat/completions"))
                self.assertEqual(result["upstream_calls"],1)
            finally:
                server.shutdown()
                task.join(timeout=3)
