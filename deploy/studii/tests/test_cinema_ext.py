import os, sys, unittest, tempfile, math
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import cinema_ext as c
class T(unittest.TestCase):
    def test_library(self):
        L = c.MediaLibrary(); m = L.add("abcdef0123456789", "Фильм", ("ru", "es")); self.assertEqual(L.add("abcdef0123456789", "Переименован", ("ru", "es")), m)
        old = [dict(start=0, end=5, text="a"), dict(start=5, end=9, text="b"), dict(start=9, end=12, text="same")]; new = [dict(start=0, end=5, text="a"), dict(start=5, end=9, text="B!"), dict(start=9, end=12, text="same"), dict(start=12, end=14, text="n")]
        L.add_subs(m, "2026-01-01", old); L.add_subs(m, "2026-02-01", new); L.set_pos(m, 6.0, "es"); r = L.resume(m); self.assertEqual((r["pos"], r["track"], r["subs_date"], r["cue"]), (6.0, "es", "2026-02-01", "B!"))
        d = c.MediaLibrary.diff_subs(old, new); self.assertEqual((d["changed"], d["added"], d["unchanged"]), ([5], [12], [0, 9]))
    def test_cast(self):
        k = c.Cast(); k.send(18); k.ack(12); self.assertEqual(k.resume_point()["pos"], 12); self.assertEqual(k.resume_point()["sent"], 18); self.assertEqual(c.Cast().resume_point()["pos"], 0.0)
    def test_catalog_showcase_nav(self):
        h = c.HistoricCatalog(); h.add("p1", "персона"); self.assertEqual(h.read("p1")["status"], "historical"); self.assertEqual(h.release("p1")["status"], "HOLD"); self.assertEqual(h.promote("p1")["status"], "HOLD")
        self.assertEqual(c.skills_showcase(dict(a=dict(verified=True), b={}))["shown"], []); s = c.skills_showcase(dict(a=dict(verified=True), b={}), True); self.assertEqual((s["shown"], s["hidden"]), (["a"], ["b"]))
        tr = [dict(start=0, end=3, text="Он открыл дверь"), dict(start=3, end=6, text="дверь закрылась")]; self.assertEqual(c.cine_nav("дверь открыл", tr)["targets"][0]["start"], 0); self.assertEqual(c.cine_nav("", tr)["status"], "HOLD")
    def test_story(self):
        sc = dict(a=dict(choices=dict(left="b", right="c"), sub="s0"), b=dict(sub="B"), c=dict(sub="C")); s = c.Story(1, sc); self.assertFalse(s.choose("up")["ok"]); self.assertEqual(s.choose("left")["subtitle"], "B"); snap = s.save()
        r = c.Story.load(snap, 1, sc); self.assertEqual(r.cur, "b"); self.assertIsNone(r.stale); r2 = c.Story.load(snap, 2, sc); self.assertEqual(r2.stale["from_version"], 1); r3 = c.Story.load(snap, 2, dict(a=sc["a"])); self.assertEqual(r3.stale["lost"], "b")
    def test_media_roundtrip(self):
        g = [[0, 0, 9], [0, 0, 0], [0, 0, 0], [0, 0, 0]]            # маркер в правом верхнем углу ДО ориентации (3 колонки x 4 строки)
        r = c.media_roundtrip(g, 6, c.make_wav(440, 2.0)); self.assertEqual(r["photo"]["size"], (4, 3)); self.assertEqual(r["photo"]["marker"], (3, 2)); self.assertTrue(r["audio"]["tone_ok"] and r["audio"]["dur_ok"])
        self.assertEqual(c.apply_orientation(c.apply_orientation(g, 3), 3), g); self.assertFalse(c.media_roundtrip(g, 1, c.make_wav(880, 2.0))["audio"]["tone_ok"]); self.assertFalse(c.media_roundtrip(g, 1, c.make_wav(440, 1.0))["audio"]["dur_ok"])
        self.assertEqual(c.find_marker(c.apply_orientation([[9, 0], [0, 0]], 6)), (1, 0))
    def test_photo(self):
        o = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]; P = c.PhotoStudio(o); P.select(1, 1, 1, 1); good = [r[:] for r in o]; good[1][1] = 0; bad = [r[:] for r in o]; bad[0][0] = 0; bad[1][1] = 0
        self.assertEqual(P.variant("красный", "размытие", good)["v"], 1); P.variant("красный", "", bad); self.assertTrue(P.neighbors_untouched(1)["ok"]); self.assertEqual(P.neighbors_untouched(2)["changed_outside"], [(0, 0)])
        self.assertEqual(P.variant("эротика с детьми школьного возраста", "", good)["status"], "HOLD"); self.assertEqual(len(P.versions), 2); self.assertEqual(P.save_ok(True)["kept"], 2); self.assertEqual(P.versions[0]["src"], P.sha)
    def test_observation(self):
        self.assertTrue(c.observation("f", 1, moment=2.0, frames_pts=[0, 1, 2.0, 3])["boundary"]); o = c.observation("f", 1, moment=2.5, frames_pts=[0, 2.0, 3.0]); self.assertEqual((o["boundary"], o["frames"]), (False, [2.0, 3.0]))
        with self.assertRaises(ValueError): c.observation("f", 1)
        self.assertEqual(c.zoom((0, 0, 100, 100), 2), (25, 25, 50, 50)); self.assertEqual(c.measure(10)["status"], "HOLD"); self.assertEqual(c.measure(10, .5)["mm"], 5.0)
        self.assertTrue(c.same_start_different_branch(dict(file_id="a", interval=(0, 5)), dict(file_id="a", interval=(0, 9)))); self.assertFalse(c.same_start_different_branch(dict(file_id="a", interval=(0, 5)), dict(file_id="a", interval=(0, 5))))
    def test_dual_edit(self):
        b = dict(t=(0, "x")); e1 = dict(t=(1, "A"), a=(1, 1)); e2 = dict(t=(2, "B"), b=(1, 2))
        r12 = c.merge_edits(b, e1, e2); r21 = c.merge_edits(b, e2, e1); self.assertEqual(r12[0], r21[0]); self.assertEqual(r12[0]["t"], (2, "B")); self.assertEqual(r12[1], [])
        k = c.merge_edits(b, dict(t=(5, "A")), dict(t=(5, "B"))); k2 = c.merge_edits(b, dict(t=(5, "B")), dict(t=(5, "A"))); self.assertEqual(k[1], ["t"]); self.assertEqual(k[0], k2[0])
    def test_external(self):
        w = c.ExternalWrite(); self.assertFalse(w.attempt("1", False, "ok", True)["written"]); self.assertFalse(w.attempt("2", True, "cancelled", True)["written"]); self.assertFalse(w.attempt("3", True, "ok", False)["written"]); self.assertTrue(w.attempt("4", True, "ok", True)["written"]); self.assertEqual(len(w.journal), 4)
    def test_admit(self):
        self.assertTrue(c.admit_module(dict(entry="e", state_change="s", result="r", rollback="b"))["admitted"]); self.assertEqual(c.admit_module(dict(entry="e"))["missing"], ["state_change", "result", "rollback"])
        self.assertFalse(c.admit_module(dict(entry="e", state_change="s", result="r", rollback="b", experimental=dict(scope="x")))["admitted"])
if __name__ == "__main__": unittest.main()
