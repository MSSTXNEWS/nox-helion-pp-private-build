import os, sys, json, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
ROOT = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = ROOT
os.environ["NOX_TOPOLOGY"] = ROOT + "/state/nox_topology.json"
os.environ["NOX_INTEGRATION_REPORT"] = ROOT + "/state/integration_report.json"
MAP = ROOT + "/map.json"; os.environ["NOX_MODEL_MAP"] = MAP
import common, roles, brain_boot, svod, council_bridge
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
def serve(models):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path == "/v1/models": b = json.dumps({"data": [{"id": m} for m in models]}).encode()
            elif self.path == "/health": b = b'{"status":"ok"}'
            else: self.send_response(404); self.end_headers(); return
            self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s

def put(rel, *files):
    d = os.path.join(ROOT, rel); os.makedirs(d, exist_ok=True)
    for f in files: open(os.path.join(d, f), "wb").write(b"x")

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._saved = (common.TOPO_FILE, brain_boot.ROOT, svod.ROOT, brain_boot.OUT, brain_boot.REPORT, brain_boot.SCAN, brain_boot.SWAP)
    @classmethod
    def tearDownClass(cls):
        common.TOPO_FILE, brain_boot.ROOT, svod.ROOT, brain_boot.OUT, brain_boot.REPORT, brain_boot.SCAN, brain_boot.SWAP = cls._saved
        common._topo["mtime"] = None
    def setUp(self):
        # изоляция от других модулей тестов (common/brain_boot читают env при импорте)
        brain_boot.ROOT = svod.ROOT = ROOT
        brain_boot.OUT = common.TOPO_FILE = os.environ["NOX_TOPOLOGY"]; brain_boot.REPORT = os.environ["NOX_INTEGRATION_REPORT"]
        common._topo["mtime"] = None
        brain_boot.SCAN = (59990, 59991); brain_boot.SWAP = "http://127.0.0.1:1"
    def boot(self, entries):
        json.dump(entries, open(MAP, "w")); t = brain_boot.main(); common._topo["mtime"] = None; return t

    def test_roles_by_disk_priority_and_hold(self):
        e = [{"name": "bge-reranker", "repo": "BAAI/bge-reranker-v2-m3", "path": "models/memory/bge-reranker", "role": "реранк"},
             {"name": "qwen3-reranker-4b", "repo": "x/Qwen3-Reranker-4B-GGUF", "path": "models/memory/qwen3-reranker-4b", "role": "реранк ОСНОВНОЙ", "note": "fallback: bge-reranker"},
             {"name": "mdeberta-xnli", "repo": "x/mDeBERTa-xnli", "path": "models/spec/nli", "role": "NLI противоречия"},
             {"name": "skywork-reward", "repo": "Skywork/Skywork-Reward-V2-Llama-3.1-8B", "path": "models/judge/sk8", "role": "критик/награда"}]
        put("models/memory/bge-reranker", "config.json", "model.safetensors")
        put("models/memory/qwen3-reranker-4b", "q.gguf.incomplete")      # докачивается -> не доступна
        t = self.boot(e)
        self.assertEqual(t["by_role"]["reranker"]["name"], "bge-reranker")   # основной ещё качается -> берём то, что есть
        self.assertNotIn("nli", t["by_role"]); self.assertNotIn("reward", t["by_role"])   # нет на диске -> нет роли
        rep = json.load(open(os.environ["NOX_INTEGRATION_REPORT"]))
        self.assertIn("nli", rep["roles_missing"]); self.assertEqual(rep["svod_stages"]["nli"]["state"][:4], "HOLD")
        self.assertTrue(any(w["name"] == "qwen3-reranker-4b" and w["status"] == "partial" for w in rep["waiting_for_download"]))
        # докачали основной -> лучшая модель подхватилась БЕЗ правки кода
        os.remove(ROOT + "/models/memory/qwen3-reranker-4b/q.gguf.incomplete"); put("models/memory/qwen3-reranker-4b", "q.gguf")
        t = self.boot(e); self.assertEqual(t["by_role"]["reranker"]["name"], "qwen3-reranker-4b")
        self.assertEqual(t["by_role"]["reranker"]["alternates"], ["bge-reranker"])
        # svod: кандидаты по роли, gguf пропускается loader'ом (нужен llama-server), HF-запасной остаётся
        self.assertEqual([c["name"] for c in svod.candidates("reranker")][:2], ["qwen3-reranker-4b", "bge-reranker"])
        self.assertEqual(svod._fmt(ROOT + "/models/memory/qwen3-reranker-4b"), "gguf")

    def test_svod_hold_without_roles(self):
        self.boot([])
        r = svod.svod("q?", {"a": "один ответ про NOX", "b": "совсем другое"})
        self.assertTrue(r["stages"]["rank"].startswith("HOLD")); self.assertTrue(r["stages"]["nli"].startswith("HOLD"))
        self.assertTrue(r["stages"]["fuse"].startswith("HOLD"))   # не падает

    def test_svod_moa_tag_and_hold(self):
        self.boot([]); calls = []
        orig = svod.ask
        svod.ask = lambda n, m, **k: (calls.append(n), "MOA-ответ" if n == "q30" else "финал")[1]
        try:
            os.environ.pop("NOX_SVOD_MOA", None)
            r = svod.svod("q?", {"a": "один ответ про NOX", "b": "совсем другое про дом"})
            self.assertTrue(r["stages"]["moa"].startswith("HOLD:no-moa-model")); self.assertIsNone(r["tag"])   # нет модели роли -> HOLD
            os.environ["NOX_SVOD_MOA"] = "q30"
            r = svod.svod("q?", {"a": "один ответ про NOX", "b": "совсем другое про дом"})
            self.assertEqual(r["tag"], "moa"); self.assertEqual(r["stages"]["fuse"], "moa"); self.assertIn("q30", calls)
        finally:
            svod.ask = orig; os.environ.pop("NOX_SVOD_MOA", None)

    def test_shards_partial(self):
        put("sh", "m-00001-of-00002.gguf")
        self.assertEqual(roles.disk_state(ROOT + "/sh")[0], "partial")
        put("sh", "m-00002-of-00002.gguf"); self.assertEqual(roles.disk_state(ROOT + "/sh")[0], "ready")

    def test_council_pool_gets_new_live_advisors(self):
        sw = serve(["qwen3-32b", "gpt-oss-20b", "GLM-4.6"]); brain_boot.SWAP = f"http://127.0.0.1:{sw.server_port}"
        e = [{"name": "qwen3-32b", "repo": "b/Qwen_Qwen3-32B-GGUF", "path": "models/warm/qwen3-32b", "role": "надёжный разум"},
             {"name": "gpt-oss-20b", "repo": "g/gpt-oss-20b-GGUF", "path": "models/warm/gpt-oss-20b", "role": "учитель"},
             {"name": "glm-47", "repo": "u/GLM-4.7-Flash-GGUF", "path": "models/big/glm", "role": "совет агентный"}]
        t = self.boot(e)
        self.assertEqual(t["extra_advisors"], ["qwen3-32b", "gpt-oss-20b"])   # крупные первыми; glm — фиксированная роль
        pool = common.council_pool(council_bridge.POOL)
        self.assertEqual(pool[-1], "body"); self.assertIn("qwen3-32b", pool)
        self.assertEqual(common.url("qwen3-32b"), brain_boot.SWAP); self.assertEqual(common.model_of("qwen3-32b"), "qwen3-32b")
        plan = common.vram_plan(pool, cap=5, budget_gb=48); self.assertLessEqual(len(plan), 5)
        self.assertEqual(roles.classify({"name": "x", "role": "новая-роль", "fn_role": "Embed"}), "embed")

if __name__ == "__main__":
    unittest.main()
