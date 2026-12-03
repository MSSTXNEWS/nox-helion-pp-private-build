import os, sys, unittest, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import persona_ext as p, media_ext as m
class T(unittest.TestCase):
    def test_persona(self):
        r = p.self_model([dict(cap="a", status="working", evidence=["e"], checked="2026-12-01"), dict(cap="b", status="working"), dict(cap="c", status="planned"), dict(cap="d", status="identity")]); self.assertEqual([x["cap"] for x in r["working"]], ["a"]); self.assertEqual(r["hold"][0]["cap"], "b")
        C = p.PersonaCache(); C.put_style("n", 1, "s", "x"); C.put_style("o", 1, "s", "y"); C.queue_voice("n", 1, "s", "j1"); C.queue_voice("o", 1, "s", "j2"); self.assertEqual(C.switch("n"), dict(style_dropped=1, voice_dropped=1)); self.assertEqual(len(C.style), 1); C.pause("o"); self.assertEqual(C.deliver("o")["status"], "HOLD")
        K = p.Continuity(tempfile.mkdtemp() + "/c.json"); K.snapshot("P", "r1", "nox", ["b"], "ru", {"k": 1}, "m1"); r = K.restore("P", "m2"); self.assertTrue(r["model_switched"]); self.assertEqual(r["voice"], "ru"); self.assertEqual(K.restore("Q")["status"], "HOLD"); self.assertEqual(K.restore("P", profile_rev="r9")["status"], "HOLD")
        d = p.delivery_contract(persona_prefix="NOX"); d2 = p.delivery_contract(pace="fast", persona_prefix="NOX"); self.assertEqual(d["prefix_sha"], d2["prefix_sha"]); self.assertNotEqual(d["dynamic"], d2["dynamic"])
        s = p.living_state({"tone": "x"}, ["c"], {"gpu": 1}); self.assertFalse(s["affect_changes_facts"]); self.assertEqual(p.apply_affect({"f": 1}, ["r"], {"tone": "warm"})["facts"], {"f": 1})
        T = p.Taste(); T.set("proj", "palette", "тёплая", "холодная"); T.set("*", "font", "serif", "mono"); T.change("proj", "palette", pos="пастель"); f = T.for_task("proj"); self.assertEqual(f["palette"]["version"], 2); self.assertIn("font", f)
        f = p.fuse_signals(("neg", .9), ("pos", .8), ("neg", .5)); g = p.fuse_signals(("neg", .9), ("neg", .8), ("neg", .5)); self.assertTrue(f["disagree"]); self.assertLess(f["confidence"], g["confidence"])
        P = p.Preference(); P.correct("нормально", "после аврала", "сарказм"); self.assertEqual(P.interpret("нормально", "после аврала", "ок"), "сарказм"); self.assertEqual(P.interpret("нормально", "обычный день", "ок"), "ок")
        e = p.queue_experiment(); self.assertEqual(len(e["runs"]), 5); self.assertFalse(e["runs"][0]["hypothesis"]["calibrated"]); self.assertEqual(p.queue_sim(seed=1), p.queue_sim(seed=1)); self.assertGreater(p.queue_sim(servers=1, service_mean=1.9)["mean_wait"], p.queue_sim(servers=3, service_mean=1.9)["mean_wait"])
    def test_video(self):
        fr = [(i * .5, [0.0] * 4) for i in range(10)] + [(5 + i * .5, [1.0] * 4) for i in range(10)]; r = m.scene_cuts(fr, period=2); self.assertIn(5.0, r["keyframes"]); self.assertGreater(len(r["keyframes"]), 2)
        tr = m.align_transcript([dict(start=1, end=2, text="a"), dict(start=10, end=11, text="b")], .5, 1); self.assertEqual(tr[0]["start"], .5); w = m.what_is_here(2.0, tr, [0, .5, 1, 5]); self.assertEqual(w["speech"], ["a"]); self.assertEqual(m.seen_so_far(5, tr), ["a"]); self.assertEqual(m.to_media_time(2, [0, .04, .09]), .09)
        ep = m.episode("e1", "t", [dict(file_id="f", revision=2, page=3)]); self.assertFalse(ep["binary_stored"]); self.assertRaises(ValueError, m.episode, "e", "t", [dict(file_id="f")])
    def test_script_music(self):
        s = "INT. КУХНЯ - УТРО\nОн входит.\nИВАН: Привет мир как дела\nЕЛЕНА: Нормально\nEXT. УЛИЦА - ДЕНЬ\nДождь."; sc = m.parse_script(s); self.assertEqual(len(sc), 2); b = m.breakdown(sc); self.assertTrue(b[0]["estimate"]); self.assertEqual(b[0]["cast"], ["ЕЛЕНА", "ИВАН"])
        r = m.rebuild_after_edit(sc, s + "\nEXT. ДВОР - ВЕЧЕР\nТихо."); self.assertEqual(len(r["kept_ids"]), 2); self.assertEqual(len(r["scenes"]), 3)
        n = m.theme(); self.assertTrue(m.check_score(n, bars=4)["ok"]); self.assertEqual(m.check_score(n)["ends_on"], 60); self.assertFalse(m.check_score(m.variation(n, 60))["ok"]); mb = m.midi_bytes(n); self.assertEqual(m.parse_midi_notes(mb), len(n))
    def test_sound_radio(self):
        pcm, prov, pk = m.mix_scene([dict(t=0, freq=440, dur=.2, pan=-1), dict(t=.3, freq=660, dur=.2, pan=1, gain=.5)]); self.assertEqual(len(prov), 2); self.assertAlmostEqual(pk, .8, 1); self.assertTrue(any(pcm)); import wave, io; self.assertEqual(wave.open(io.BytesIO(m.wav_stereo(pcm))).getnchannels(), 2)
        R = m.Radio(max_buf=2); [R.push(dict(seed=i)) for i in range(4)]; self.assertEqual(len(R.buf), 2); self.assertEqual(R.seeds, [0, 1, 2, 3]); R.tts_on(True); self.assertEqual(R.gain(), .25); self.assertEqual(R.hard_off()["handles"], 0); self.assertFalse(R.push(dict(seed=9)))
        self.assertEqual(len(m.crossfade([1.0] * 10, [0.0] * 10, 4)), 16); self.assertEqual(m.neuro_music_backend()["status"], "HOLD")
if __name__ == "__main__": unittest.main()
