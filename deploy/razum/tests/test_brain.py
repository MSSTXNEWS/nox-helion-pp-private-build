import os, sys, json, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = ROOT
os.environ["NOX_TOPOLOGY"] = ROOT + "/state/nox_topology.json"
import common, brain_boot, selfimprove, concurrent.futures as cf

def serve(models, port=0):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/v1/models":
                b = json.dumps({"data": [{"id": m} for m in models]}).encode()
            elif self.path == "/health": b = b'{"status":"ok"}'
            else: self.send_response(404); self.end_headers(); return
            self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    s = HTTPServer(("127.0.0.1", port), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s

class T(unittest.TestCase):
    def test_boot_and_read(self):
        saved = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("NOX_PORT_")}
        self.addCleanup(os.environ.update, saved)
        sw = serve(["GLM-4.6-355b", "qwq-32b", "Qwen-Coder-32B"]); res = serve(["opus-distill-27b"])
        brain_boot.SWAP = f"http://127.0.0.1:{sw.server_port}"
        brain_boot.SCAN = (res.server_port, res.server_port + 1)
        t = brain_boot.main()
        a = t["advisors"]
        self.assertEqual(a["opus"]["status"], "up"); self.assertEqual(a["opus"]["kind"], "resident")
        self.assertEqual(a["glm"]["via"], "swap"); self.assertEqual(a["qwq"]["model"], "qwq-32b")
        self.assertEqual(a["coder"]["status"], "up")
        self.assertEqual(a["cascade"]["status"], "down"); self.assertEqual(a["ctx"]["status"], "down")  # не выдумываем
        self.assertEqual(common.url("opus"), f"http://127.0.0.1:{res.server_port}")
        self.assertIsNone(common.url("cascade"))
        self.assertEqual(common.model_of("glm"), "GLM-4.6-355b")
        os.environ["NOX_CASCADE_URL"] = "http://x:1"; self.assertEqual(common.url("cascade"), "http://x:1")  # env перекрывает
        del os.environ["NOX_CASCADE_URL"]
        # VRAM: swap-модели по 20ГБ (нет данных) на 48ГБ: резидентный opus 27b*0.6=16 -> свободно 32 -> один swap
        plan = common.vram_plan(["opus", "glm", "coder", "qwq"], cap=5, budget_gb=48)
        self.assertIn("opus", plan); self.assertLess(len(plan), 4)   # крупные swap разом не влезают
        self.assertEqual(len(common.vram_plan(["opus", "glm", "coder", "qwq"], cap=2, budget_gb=48)), 2)
    def test_gather_not_wait_slowest(self):
        ex = cf.ThreadPoolExecutor(4)
        fs = {ex.submit(lambda: "быстро"): "a", ex.submit(lambda: (time.sleep(3), "медленно")[1]): "b"}
        t0 = time.time(); got, late = common.gather(fs, deadline=10, grace=0.3)
        self.assertLess(time.time() - t0, 2); self.assertEqual(got, {"a": "быстро"}); self.assertEqual(late, ["b"])
        ex.shutdown(wait=False, cancel_futures=True)
    def test_gated(self):
        r = selfimprove.absorb(); self.assertEqual(r["status"], "GATED")
        self.assertFalse(os.path.exists(ROOT + "/state/TRAIN_OK"))
        self.assertTrue(selfimprove.feedback("q", "a", "👍")["ok"]); selfimprove.feedback("q", "плохо", -1, better="хорошо")
        m = json.load(open(ROOT + "/state/train_corpus/MANIFEST.json"))
        self.assertEqual(m["files"]["dpo_feedback.jsonl"]["lines"], 2); self.assertEqual(len(m["files"]["dpo_feedback.jsonl"]["sha256"]), 64)
        self.assertEqual(selfimprove.absorb()["status"], "GATED")
if __name__ == "__main__": unittest.main()
