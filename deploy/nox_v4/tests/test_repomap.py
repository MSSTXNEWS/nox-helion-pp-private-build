import os, subprocess, sys, tempfile, unittest
from unittest import mock
from pathlib import Path
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import repomap as R
def w(root, rel, txt):
    p = os.path.join(root, rel); os.makedirs(os.path.dirname(p), exist_ok=True); Path(p).write_text(txt, encoding="utf-8")
def mkrepo():
    d = tempfile.mkdtemp(); subprocess.run(["git", "init", "-q", d]); subprocess.run(["git", "-C", d, "config", "user.email", "t@t"]); subprocess.run(["git", "-C", d, "config", "user.name", "t"])
    for i in range(1, 5): w(d, "pkg/f%d.py" % i, "def unrelated_%d():\n    return %d\n" % (i, i) + "# pad\n" * 50)
    w(d, "pkg/big.py", "# header\n" + "x = 1\n" * 4000 + "\ndef rate_limited_fetch(url, retries=3):\n    \"\"\"Скачивает с лимитом.\"\"\"\n    return url\n")   # >12k символов до символа
    w(d, "pkg/user.py", "from big import rate_limited_fetch\n\ndef run():\n    return rate_limited_fetch('u')\n")
    subprocess.run(["git", "-C", d, "add", "-A"]); subprocess.run(["git", "-C", d, "commit", "-qm", "i"]); return d
class T(unittest.TestCase):
    def test_finds_dependency_beyond_first_4_files_and_12k(self):
        d = mkrepo(); idx = R.Index(d, base="b1").build(); self.assertGreater(len(Path(d + "/pkg/big.py").read_text(encoding="utf-8").split("def rate_limited_fetch")[0]), 12000)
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
        w(d, "pkg/big.py", Path(d + "/pkg/big.py").read_text(encoding="utf-8") + "\ndef extra(): return 1\n"); ch = idx.update(["pkg/big.py", "pkg/f1.py"])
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
    def test_batch_reads_each_indexed_file_once_and_returns_unique_line(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(24):
                w(d, "file_%02d.py" % i, "# no relevant lines\n")
            w(d, "uses.py", "def target_1(): pass\ndef test():\n    return target_1() + target_1() + target_2()\n")
            idx = R.Index(d).build()
            names = ["target_%d" % i for i in range(1, 7)]
            with mock.patch.object(idx, "_read", wraps=idx._read) as read:
                result = idx.callsites_many(names)
                self.assertEqual(read.call_count, len(idx.files))
            self.assertEqual(result["target_1"], result["target_2"])
            self.assertEqual([(x["path"], x["line"]) for x in result["target_1"]], [("uses.py", 3)])
            self.assertEqual(result["target_3"], [])
    def test_batch_never_returns_changed_untracked_or_external_content(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
            w(d, "seed.py", "def target_1(): pass\n")
            w(d, "uses.py", "target_1(); old()\n")
            w(outside, "private.py", "target_1(); SECRET_PRIVATE()\n")
            os.symlink(os.path.join(outside, "private.py"), os.path.join(d, "outside.py"))
            idx = R.Index(d).build()
            self.assertIn("old()", idx.callsites("target_1")[0]["text"])
            before = os.stat(os.path.join(d, "uses.py"))
            w(d, "uses.py", "target_1(); new()\n")
            os.utime(os.path.join(d, "uses.py"), ns=(before.st_atime_ns, before.st_mtime_ns))
            w(d, "new_unindexed.py", "target_1(); SECRET_UNINDEXED()\n")
            self.assertEqual(idx.callsites("target_1"), [])
            idx.update(["uses.py"])
            self.assertIn("new()", idx.callsites("target_1")[0]["text"])
    def test_bundle_does_not_mix_old_index_and_new_full_file(self):
        with tempfile.TemporaryDirectory() as d:
            w(d, "target.py", "def target(): return 'old'\n")
            idx = R.Index(d).build()
            w(d, "target.py", "def target(): return 'new'\n")
            b = R.build_bundle(idx, "target", hint_files=["target.py"])
            self.assertIn("changed_after_index:target.py", b["truncated"])
            self.assertNotIn("'new'", b["text"])
            self.assertNotIn("target.py", b["files_full"])
if __name__ == "__main__": unittest.main()
