import os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import repomap as R
def w(root, rel, txt):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(txt)
def mkrepo():
    d = tempfile.mkdtemp(); subprocess.run(["git", "init", "-q", d]); subprocess.run(["git", "-C", d, "config", "user.email", "t@t"]); subprocess.run(["git", "-C", d, "config", "user.name", "t"])
    for i in range(1, 5): w(d, "pkg/f%d.py" % i, "def unrelated_%d():\n    return %d\n" % (i, i) + "# pad\n" * 50)
    w(d, "pkg/big.py", "# header\n" + "x = 1\n" * 4000 + "\ndef rate_limited_fetch(url, retries=3):\n    \"\"\"Скачивает с лимитом.\"\"\"\n    return url\n")   # >12k символов до символа
    w(d, "pkg/user.py", "from big import rate_limited_fetch\n\ndef run():\n    return rate_limited_fetch('u')\n")
    subprocess.run(["git", "-C", d, "add", "-A"]); subprocess.run(["git", "-C", d, "commit", "-qm", "i"]); return d
class T(unittest.TestCase):
    def test_finds_dependency_beyond_first_4_files_and_12k(self):
        d = mkrepo(); idx = R.Index(d, base="b1").build(); self.assertGreater(len(open(d + "/pkg/big.py").read().split("def rate_limited_fetch")[0]), 12000)
        b = R.build_bundle(idx, "поправить rate_limited_fetch retries", budget_tokens=2500)
        self.assertIn("def rate_limited_fetch(url, retries=3)", b["text"]); self.assertIn("pkg/user.py", b["text"])        # сигнатура + call site
        self.assertNotIn("def unrelated_1", b["text"]); self.assertLessEqual(b["metrics"]["input_tokens_est"], 2600)
        self.assertTrue(any(t.startswith("full:") for t in b["truncated"]) or "big.py" not in b["files_full"])             # усечение помечено явно
        sp = idx.get_span("pkg/big.py", 4002, 4010); self.assertIn("rate_limited_fetch", sp["text"]); self.assertEqual(len(sp["blob_sha"]), 40)
    def test_no_invented_api_for_missing_file(self):
        idx = R.Index(mkrepo()).build(); self.assertIn("error", idx.get_span("pkg/../../etc/passwd")); self.assertIn("error", idx.get_span("nope.py"))
    def test_incremental_and_cache_invalidation(self):
        d = mkrepo(); idx = R.Index(d, base="b1").build(); n0 = idx.reparsed; k0 = idx.key; c = R.Cache()
        b = R.build_bundle(idx, "rate_limited_fetch", model="m", template="t", adapter="a"); c.put(b["prefix_key"], b); self.assertIsNotNone(c.get(b["prefix_key"]))
        w(d, "pkg/big.py", open(d + "/pkg/big.py").read() + "\ndef extra(): return 1\n"); ch = idx.update(["pkg/big.py", "pkg/f1.py"])
        self.assertEqual(ch, ["pkg/big.py"]); self.assertEqual(idx.reparsed, n0 + 1); self.assertNotEqual(idx.key, k0)
        b2 = R.build_bundle(idx, "rate_limited_fetch", model="m", template="t", adapter="a"); self.assertNotEqual(b2["prefix_key"], b["prefix_key"]); self.assertIsNone(c.get(b2["prefix_key"]))
        b3 = R.build_bundle(idx, "другая цель", model="m", template="t", adapter="a"); self.assertNotEqual(b3["prefix_key"], b2["prefix_key"])           # цель в ключе
        b4 = R.build_bundle(idx, "rate_limited_fetch", model="m2", template="t", adapter="a"); self.assertNotEqual(b4["prefix_key"], b2["prefix_key"])      # модель в ключе
        b5 = R.build_bundle(idx, "rate_limited_fetch", model="m", template="t", adapter="a", tail="поправка владельца"); self.assertEqual(b5["prefix_key"], b2["prefix_key"]); self.assertEqual(b5["fresh_tail"], "поправка владельца")
    def test_telemetry_gate_and_review_packet(self):
        b = R.build_bundle(R.Index(mkrepo()).build(), "rate_limited_fetch"); self.assertTrue(b["metrics"]["prefill_reuse"].startswith("UNMEASURED"))
        R.record_telemetry(b, 800, 1000); self.assertEqual(b["metrics"]["prefill_reuse"]["ratio"], 0.8); self.assertIsNone(R.review_packet("s", "d", "t", ["a"])["author_narrative"])
    def test_non_python_symbols(self):
        d = tempfile.mkdtemp(); w(d, "a.js", "export async function loadUser(id) {}\nconst save = (x) => x\nclass Repo {}\n"); idx = R.Index(d).build()
        self.assertEqual({s["name"] for s in idx.files["a.js"]["symbols"]}, {"loadUser", "save", "Repo"})
if __name__ == "__main__": unittest.main()
