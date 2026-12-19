import json, os, pathlib, sys, tempfile, unittest, importlib, time
K = pathlib.Path(__file__).resolve().parent.parent
for s in ("organs/lexicon", "organs/swarm", "features/voice"): sys.path.insert(0, str(K / s))

class T(unittest.TestCase):
    def test_gen(self):
        root = pathlib.Path(tempfile.mkdtemp()); os.environ.update(NOX_ROOT=str(root))
        for f in ("organs/a.py", "ops/b.sh", "config/c.json", "models/x.json", "state/s.json"): (root / f).parent.mkdir(parents=True, exist_ok=True); (root / f).write_text("x=1\n")
        (root / "organs/empty.py").write_text("")
        (root / "state/proposals/canon_gap").mkdir(parents=True); (root / "state/proposals/canon_gap/cards.jsonl").write_text(
            json.dumps({"card_id": "CG-1", "title": "правка organs/a.py"}) + "\n" + json.dumps({"card_id": "CG-2", "title": "без пути"}) + "\n")
        (root / "state/nox_subagents").mkdir(parents=True); sc = root / "state/nox_subagents/scaler.status.json"
        import ready_task_gen as G; importlib.reload(G)
        self.assertEqual(G.once()["status"], "HOLD")
        sc.write_text(json.dumps({"utilization_control": {"ready_work": 0}}))
        r = G.once(); self.assertEqual(r["status"], "OK"); self.assertEqual(r["appended"], 4)  # card CG-1 + a.py + b.sh + c.json
        rows = [json.loads(l) for l in open(G.BATCH)]
        self.assertTrue(all(x["handler"] == "code_check" and x["status"] == "READY_SAFE" and (root / x["carrier"]).is_file() for x in rows))
        self.assertFalse(any("CG-2" in x["task_id"] or "models" in x["carrier"] or "empty" in x["carrier"] for x in rows))
        self.assertEqual(G.once()["status"], "EXHAUSTED")
        sc.write_text(json.dumps({"utilization_control": {"ready_work": 99}})); self.assertEqual(G.once()["status"], "SKIP_ENOUGH_WORK")
        sc.write_text(json.dumps({"utilization_control": {"ready_work": 0}})); time.sleep(1.1); os.utime(root / "organs/a.py", (time.time() + 5, time.time() + 5))
        self.assertEqual(G.once()["generated"], 2)  # a.py изменён -> новая проверка файла и карточки
        (root / "STOP").touch(); self.assertEqual(G.once()["status"], "STOP")
    def test_lexicon(self):
        os.environ["NOX_ROOT"] = tempfile.mkdtemp()
        import lexicon_core as L, lexicon_api as A; importlib.reload(L); importlib.reload(A)
        d = tempfile.mkdtemp(); L.DB = pathlib.Path(d) / "l.db"; self.assertEqual(L.selftest()["selftest"], "ok")
        st, _ = A.handle("POST", "/v7/lexicon/entries", None, {"term": "минута", "lang": "ru", "gender": "f", "spoken": None, "weight": 3}); self.assertEqual(st, 200)
        st, o = A.handle("POST", "/v7/lexicon/preprocess", None, {"text": "2 минуты, 5%", "lang": "ru"}); self.assertEqual(o["text"], "две минуты, пять процентов")
        self.assertEqual(A.handle("GET", "/v7/lexicon/lookup", {"term": "нет", "lang": "ru"})[0], 404)
        self.assertEqual(A.handle("GET", "/v7/lexicon/bias", {"lang": "xx"})[0], 400)
        self.assertEqual(A.handle("GET", "/v7/lexicon/bias", {"lang": "ru"})[1]["terms"], 1)
        self.assertEqual(A.handle("POST", "/v7/lexicon/entries", None, {"term": "z", "lang": "ru", "gender": "q"})[0], 400)
    def test_voice(self):
        import voice as V; self.assertEqual(V.selftest()["selftest"], "ok")
        os.environ["NOX_ROOT"] = tempfile.mkdtemp(); importlib.reload(V)
        with self.assertRaises(V.VoiceHold): V.tts("привет", "ru", "/tmp/o.wav")
        self.assertIn("verdict", V.check())
if __name__ == "__main__": unittest.main(verbosity=1)
