import os, sys, unittest, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import workspace_ext as w
class T(unittest.TestCase):
    def test_commands(self):
        b = w.CommandBus(); b.register("export", lambda sel: sel and sel["type"] == "doc"); b.register("filter", lambda sel: True)
        b.publish("p1", ["export", "filter", "ghost"], selected=dict(id="o1", type="image")); a = {c["cmd"]: c for c in b.available()}
        self.assertFalse(a["export"]["enabled"]); self.assertTrue(a["filter"]["enabled"]); self.assertEqual(a["ghost"]["reason"], "нет обработчика"); self.assertEqual(a["filter"]["selected"]["id"], "o1")
        b.unregister("filter"); self.assertFalse([c for c in b.palette("fil")][0]["enabled"]); b.publish("p2", ["export"], dict(type="doc")); self.assertEqual([c["cmd"] for c in b.available()], ["export"]); self.assertTrue(b.available()[0]["enabled"])
    def test_world(self):
        b = w.WorldBoard(); a = b.add("note", "A"); c = b.add("note", "C"); l = b.link(a, c); self.assertEqual(b.remove(a), [l]); n = b.add("note", "N"); self.assertNotEqual(n, a)
        b2 = w.WorldBoard.load(b.dump()); self.assertEqual(b2.add("x", "y"), "o-4"); self.assertEqual(b2.journal[0]["removed"], a)
        with self.assertRaises(KeyError): b2.link("o-1", c)
    def test_event_effect(self):
        e = w.EventEffect("queue"); self.assertFalse(e.state(10)["animate"]); self.assertFalse(e.feed(dict(type="other", ts=1))); self.assertFalse(e.feed(dict(type="queue"))); self.assertTrue(e.feed(dict(type="queue", ts=5)))
        self.assertEqual(e.state(10)["state"], "live"); self.assertEqual(e.state(100)["state"], "stale"); self.assertFalse(e.state(100)["animate"])
    def test_themes(self):
        t = w.ThemeControl(); t.set("density", "roomy")
        for th in w.THEMES: t.switch(th); self.assertEqual(t.effective()["density"], "roomy")
        t.os_reduced = True; self.assertEqual(t.effective()["motion"], "off")
        with self.assertRaises(ValueError): t.set("color", "neon")
    def test_visual(self):
        self.assertEqual(w.render_plan("MAX", frame_ms=10)["scene"], "quality"); p = w.render_plan("MAX", frame_ms=30); self.assertEqual(p["mode"], "ECO"); self.assertTrue(p["reason"])
        self.assertFalse(w.render_plan("MAX", reduced_motion=True)["continuous_motion"]); self.assertEqual(w.hit_targets([("a", 44, 44), ("b", 30, 50)]), ["b"])
    def test_research(self):
        r = w.ResearchSpace("q"); r.source("s1", "T", "Земля круглая. Вода мокрая."); r.excerpt("e1", "s1", "Вода мокрая")
        with self.assertRaises(ValueError): r.excerpt("e2", "s1", "Огонь холодный")
        r.hypothesis("h1", "x", pro=["e1"]); r.hypothesis("h2", "y"); r.hypothesis("h3", "z", pro=["e1"], con=["e1"]); self.assertEqual([r.status(h) for h in ("h1", "h2", "h3")], ["supported", "unsupported", "contested"])
    def test_objects(self):
        o = w.Objects(); d1 = o.create("doc", "a", "same"); d2 = o.create("doc", "b", "same"); im = o.create("image", "x")
        self.assertTrue(o.run(d2, "edit", 1, "b2")["ok"]); self.assertEqual(o.o[d1]["content"], "a"); self.assertEqual(o.o[d2]["history"], ["b"]); self.assertFalse(o.run(d2, "edit", 1, "b3")["ok"]); self.assertFalse(o.run(im, "edit")["ok"]); self.assertFalse(o.run("obj-99", "edit")["ok"])
    def test_sketch(self):
        r = w.sketch_to_requirements([dict(x=0, y=0, w=50, h=50, label="шапка"), dict(x=25, y=25, w=50, h=50, label="лента"), dict(x=0, y=60, w=10, h=10), dict(x=90, y=90, w=50, h=50, label="вне")], 100, 100)
        self.assertEqual(len(r["requirements"]), 2); self.assertEqual(len(r["clarify"]), 2); self.assertEqual(r["overlaps"], [("REQ-1", "REQ-2")]); self.assertEqual(r["requirements"][0]["norm"]["w"], .5)
    def test_book(self):
        ed = dict(id="ed1", chapters={1: "Он вошёл в дом.", 2: "Дом сгорел."})
        a = w.book_answer(ed, [dict(chapter=1, quote="вошёл в дом"), dict(chapter=2, quote="сгорел"), dict(chapter=1, quote="выдумка"), dict(chapter=1, quote="символ дома", kind="interpretation")], reader_chapter=1)
        self.assertEqual(len(a["verbatim"]), 1); self.assertEqual(a["verbatim"][0]["offset"], 3); self.assertEqual(len(a["dropped"]), 2); self.assertEqual(a["interpretation"][0]["label"], "толкование, не цитата")
        self.assertEqual(len(w.book_answer(ed, [dict(chapter=2, quote="сгорел")], 1, mode="free")["verbatim"]), 1)
    def test_resonance(self):
        r = w.Resonance(); self.assertTrue(r.go("почему?", "file", "a.txt", anchor=3)["ok"]); self.assertFalse(r.go("q", "web", "x")["ok"]); self.assertEqual(r.back()["question"], "почему?"); self.assertFalse(r.back()["ok"])
    def test_work(self):
        p = tempfile.mkdtemp() + "/w.json"; b = w.WorkBoard(p); b.add("c1", "t", "ann"); self.assertTrue(b.move("c1", "doing", 1)["ok"]); r = b.move("c1", "done", 1); self.assertTrue(r["conflict"]); self.assertFalse(b.move("c1", "zzz", 2)["ok"])
        b2 = w.WorkBoard(p); self.assertEqual(b2.c["c1"]["col"], "doing"); self.assertTrue(b2.finish("c1", "ok", "f.docx", 2)["ok"]); self.assertEqual(w.WorkBoard(p).c["c1"]["file"], "f.docx")
    def test_reading(self):
        bl = [dict(id="p3", col=2, y=1, kind="p"), dict(id="fn", col=1, y=5, kind="footnote"), dict(id="p1", col=1, y=1, kind="p"), dict(id="p2", col=1, y=9, kind="p"), dict(id="L2", col=2, y=3, kind="link"), dict(id="L1", col=1, y=2, kind="link")]
        self.assertEqual(w.reading_order(bl), ["p1", "L1", "p2", "fn", "p3", "L2"]); self.assertTrue(w.tab_order_check(bl, ["L1", "L2"])["ok"]); self.assertFalse(w.tab_order_check(bl, ["L2", "L1"])["ok"])
        self.assertEqual(w.cell_headers(dict(headers=["A", "B"], rows=[[1, 2]])), [(1, "A"), (2, "B")]); self.assertEqual(w.screen_reader_live()["status"], "HOLD")
    def test_tutor(self):
        o = w.tutor_step("filter", True, auto_change="удалить дубли"); self.assertTrue(o["question"]); self.assertFalse(o["applied"]); self.assertFalse(w.tutor_apply(dict(o), False)["applied"]); self.assertTrue(w.tutor_apply(dict(o), True)["applied"])
        self.assertIn("3 из 10", w.tutor_step("filter", False, rows=(3, 10))["hint"])
if __name__ == "__main__": unittest.main()
