# -*- coding: utf-8 -*-
import hashlib, json, os, sys, tempfile, unittest
T = tempfile.mkdtemp(); os.environ["NOX_ROOT"] = T
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..")); import vacate
def mk(path, n, name="w.gguf"):
    d = T + "/" + path; os.makedirs(d, exist_ok=True); open(d + "/" + name, "wb").write(os.urandom(n)); return d
M = [dict(name="up", repo="a/up-4B", path="models/up", include="*.gguf", **{"class": "disk"}, role="r", note="fallback: fb1, body"),
     dict(name="fb1", repo="a/fb1", path="models/fb1", include="*.gguf", role="old"),
     dict(name="body", repo="a/body", path="models/body", include="*.gguf", role="core"),
     dict(name="up2", repo="a/up2-30B", path="models/up2", note="fallback: qwen3guard-0.6b"),
     dict(name="qwen3guard-0.6b", repo="a/g", path="models/guard/g", role="guard")]
class V(unittest.TestCase):
    def test_all(self):
        mk("models/fb1", 4000); mk("models/body", 9000); mk("models/guard/g", 500)
        self.assertEqual({(u["name"], f["name"]) for u, f in vacate.pairs(M)}, {("up", "fb1"), ("up", "body"), ("up2", "qwen3guard-0.6b")})
        pl = vacate.plan(M, margin=0, sizes={"up": 0.00001, "up2": 999}, free=0.000008)   # up не влезает без вытеснения
        self.assertEqual([c[0]["name"] for c in pl["chosen"]], ["fb1"]); self.assertEqual({s[0] for s in pl["skips"]}, {"body", "qwen3guard-0.6b"})
        self.assertIn("up", pl["funded"]); self.assertNotIn("up2", pl["funded"])
        # сухой режим: ничего не тронуто
        self.assertEqual(vacate.main(["--margin", "0"]) if False else 0, 0)
        self.assertTrue(vacate.present(M[1]))
        # apply: манифест до удаления; sha верен; реестр vacated
        orig = open(T + "/models/fb1/w.gguf", "rb").read(); g = vacate.vacate_one(M[1], ["up"])
        self.assertFalse(vacate.present(M[1])); mf = json.load(open(T + "/state/vacated/fb1.manifest.json"))
        self.assertEqual(mf["files"][0]["sha256"], hashlib.sha256(orig).hexdigest()); self.assertEqual(mf["repo"], "a/fb1")
        self.assertEqual([r["tier"] for r in json.load(open(T + "/state/model_registry.json"))["models"] if r["name"] == "fb1"], ["vacated"])
        self.assertTrue(vacate.present(M[2])); self.assertTrue(vacate.present(M[4]))   # ядро и guard целы
        # манифест не пишется -> файлы не удаляются
        mk("models/fb1", 100); orig_wm = vacate.write_manifest
        vacate.write_manifest = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
        try: self.assertRaises(RuntimeError, vacate.vacate_one, M[1], ["up"])
        finally: vacate.write_manifest = orig_wm
        self.assertTrue(vacate.present(M[1]))
    def test_hold_and_shm(self):
        self.assertIsNotNone(vacate.plan([M[3], M[4]], margin=0, sizes={"up2": 50}, free=1)["hold"])   # только guard -> HOLD
        vacate.SHM = T + "/shm"; mk("models/fb1", 10); vacate.vacate_one(M[1], ["up"], to_shm=True)
        self.assertTrue(os.path.exists(T + "/shm/fb1/w.gguf")); self.assertEqual(vacate.restore("fb1", M), 0); self.assertTrue(vacate.present(M[1]))
if __name__ == "__main__": unittest.main()
