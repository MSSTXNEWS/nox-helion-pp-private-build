"""Integration test: pinned Exec3 source and proof wrapper against synthetic SSE."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import tempfile
import threading

WORKTREE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WORKTREE / "harness"), str(WORKTREE / "model_config")]
from candidate_fixture_harness import execute

REV = "ce22614dcebf64ae2cf486088a072ecb6e217243"


def run(stage):
    pipeline_calls = []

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
            codes = re.findall(r"(?<!\d)[0-9]{6}(?!\d)", obj["messages"][-1]["content"])
            if len(codes) != 1 or obj.get("stream") is not True:
                return self.send_error(400)
            pipeline_calls.append(codes[0])
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for chunk in (codes[0][:3], codes[0][3:]):
                event = {"choices": [{"delta": {"content": chunk}}]}
                self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode())
                self.wfile.flush()
            self.wfile.write(b"data: [DONE]\n\n")

    if sum(1 for _ in stage.glob("*.py")) < 50:
        raise RuntimeError("expected the assembled runtime plus checked dependencies")
    files = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in stage.glob("*.py")}
    with tempfile.TemporaryDirectory() as root, ThreadingHTTPServer(("127.0.0.1", 0), Model) as backend:
        root = Path(root)
        topology = root / "nox_topology.json"
        manifest = root / "pins.json"
        origin = f"http://127.0.0.1:{backend.server_port}"
        topology.write_text(json.dumps({"body": {"url": origin, "status": "up",
                                                 "via": "direct", "kind": "resident"}}))
        manifest.write_text(json.dumps({"revision": REV, "files": files}))
        thread = threading.Thread(target=backend.serve_forever, daemon=True)
        thread.start()
        try:
            result = execute(stage, manifest, REV, files["razum_service.py"], topology, origin)
            print(json.dumps(result, sort_keys=True))
            assert result["fixture_runtime"] == "PASS" and result["live_candidate"] == "NOT_RUN"
            assert len(pipeline_calls) == 1
        finally:
            backend.shutdown()
            thread.join(timeout=3)


if __name__ == "__main__":
    if not sys.flags.optimize and len(sys.argv) == 2:
        run(Path(sys.argv[1]).resolve())
    else:
        raise SystemExit("fixture requires one assembled runtime path and assertions enabled")
