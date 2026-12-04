"""Full Razum process + synthetic model protocol. Never opens a live model route."""
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time


def run(runtime):
    expected = [str(100000 + secrets.randbelow(900000)) for _ in range(2)]
    while expected[1] == expected[0]:
        expected[1] = str(100000 + secrets.randbelow(900000))
    observed = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            if self.path != "/v1/chat/completions":
                return self.send_error(404)
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length < 65536:
                return self.send_error(400)
            obj = json.loads(self.rfile.read(length))
            message = obj["messages"][-1]
            codes = re.findall(r"(?<!\d)[0-9]{6}(?!\d)", message["content"])
            if (obj.get("stream") is not True or message["role"] != "user"
                    or len(codes) != 1 or len(observed) >= 2 or codes[0] != expected[len(observed)]):
                return self.send_error(400)
            observed.append(codes[0])
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for chunk in (codes[0][:3], codes[0][3:]):
                event = {"choices": [{"delta": {"content": chunk}}]}
                self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode())
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")

    with ThreadingHTTPServer(("127.0.0.1", 0), Model) as backend, tempfile.TemporaryDirectory() as work:
        (Path(work) / "state").mkdir()
        thread = threading.Thread(target=backend.serve_forever, daemon=True)
        thread.start()
        with socket.socket() as reserve:
            reserve.bind(("127.0.0.1", 0))
            port = reserve.getsockname()[1]
        token = secrets.token_urlsafe(34)
        env = {
            "PATH": os.environ["PATH"], "HOME": work, "LC_ALL": "C.UTF-8",
            "NOX_ROOT": work, "NOX_RAZUM_HOST": "127.0.0.1", "NOX_RAZUM_PORT": str(port),
            "NOX_BODY_URL": f"http://127.0.0.1:{backend.server_port}",
            "NOX_BACKEND_013": "1", "NOX_STYLE": "0", "NOX_ILLUSTRATE": "0",
            "NOX_WEB_SEARCH": "0", "NOX_MEM_WRITE": "0",
            "NOX_OWNER_KEYRING": json.dumps([{"sha256": hashlib.sha256(token.encode()).hexdigest(),
                                               "principal": "fixture", "scope": "write"}]),
        }

        def request(path, body=None, key=None):
            h = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
            try:
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Authorization"] = "Bearer " + key
                h.request("GET" if body is None else "POST", path,
                          None if body is None else json.dumps(body), headers)
                res = h.getresponse()
                data = res.read(65537)
                if len(data) > 65536:
                    raise RuntimeError("oversized fixture response")
                return res.status, data
            finally:
                h.close()

        with (Path(work) / "process.log").open("w+") as log:
            child = subprocess.Popen([sys.executable, "-B", str(runtime.resolve())],
                                     cwd=work, env=env, stdout=log, stderr=log)
            try:
                for _ in range(60):
                    if child.poll() is not None:
                        log.seek(0)
                        raise RuntimeError(log.read(4000))
                    try:
                        if request("/health")[0] == 200:
                            break
                    except OSError:
                        pass
                    time.sleep(.05)
                else:
                    raise RuntimeError("Razum health did not start")
                for code in expected:
                    msg = {"q": f"Служебная проверка: выведи ровно число {code}.",
                           "depth": 0, "source": "fixture", "stream": True}
                    assert request("/chat", msg)[0] == 401
                    status, raw = request("/chat", msg, token)
                    events = [json.loads(line) for line in raw.splitlines()]
                    done = [item for item in events if item.get("t") == "done"]
                    assert status == 200 and len(done) == 1 and done[0].get("status") == "ok"
                    assert done[0].get("final", "").strip() == code and done[0].get("path") == "body"
                    assert "".join(item["text"] for item in events if item.get("t") == "delta").strip() == code
                assert observed == expected
                print("PASS candidate_process_to_model_protocol turns=2 actual_no_model=true")
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=3)
                backend.shutdown()
                thread.join(timeout=3)


if __name__ == "__main__":
    if not sys.flags.optimize and len(sys.argv) == 2:
        run(Path(sys.argv[1]))
    else:
        raise SystemExit("fixture requires one assembled runtime path and assertions enabled")
