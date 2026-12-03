import os, sys, unittest, tempfile, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import web_atlas as w
class T(unittest.TestCase):
    def test_inventory(self):
        d = tempfile.mkdtemp(); os.makedirs(d + "/marked"); open(d + "/marked/m.js", "w").write("x"); json.dump(dict(version="1", license="MIT"), open(d + "/marked/meta.json", "w"))
        r = w.inventory(d); self.assertEqual(r["marked"]["status"] if "marked" in r else r["marked"]["status"], "OK"); self.assertEqual(r["ECharts"]["status"], "HOLD")
    def test_atlas(self):
        A = w.Atlas(); A.add("a", "b"); A.add("b", panels=0); A.add("c", status="HOLD", hold_reason="нет сервера"); A.add("d", status="HOLD"); A.add("a2", alias_of="a")
        s = A.stats(); self.assertEqual(s["unique"], 4); self.assertEqual(s["counted_as_done"], 1); self.assertTrue(A.resolve("a2")["known"]); self.assertFalse(A.resolve("zz")["known"])
    def test_reader(self):
        p = tempfile.mkdtemp() + "/r.json"; R = w.Reader(p); R.set_pos("book", 12); bid = R.bookmark("book", 12); R.save_doc("d1", "v1"); R.save_doc("d1", "v2"); R.save_canvas("c1", [dict(id="o1", x=1), dict(id="o2", x=2)])
        R2 = w.Reader(p); self.assertEqual(R2.d["pos"]["book"], 12); self.assertEqual(R2.d["marks"]["book"][bid], 12); self.assertEqual(R2.d["docs"]["d1"][-1]["text"], "v2"); self.assertEqual(R2.d["canvas"]["c1"]["o2"]["x"], 2); self.assertIn("d1@2", R2.share_link("d1")); self.assertEqual(R2.quote_target(dict(page=3, span=(1, 2)))["open"], "right_panel")
        self.assertIn("недоступен", w.service_status(False, "doc")["banner"])
    def test_hold_pages(self):
        self.assertEqual(w.page_actions("Security")["actions"], []); self.assertTrue(w.page_actions("Security", dict(admitted=True))["hold"]); self.assertEqual(w.page_actions("Security", dict(admitted=True, result=True, declared=["scan"]))["actions"], ["scan"]); self.assertEqual(w.page_actions("Chat")["actions"], ["*"])
    def test_fresh_notices(self):
        self.assertEqual(w.freshness(None, 100, 10)["state"], "unknown"); self.assertEqual(w.freshness(50, 100, 10)["state"], "stale"); N = w.Notices(); N.push("k", "t"); N.push("k", "t"); self.assertEqual(len(N.visible()), 1); self.assertEqual(N.visible()[0]["count"], 2); self.assertEqual(w.orb_state(0, False, False), "unknown")
if __name__ == "__main__": unittest.main()
