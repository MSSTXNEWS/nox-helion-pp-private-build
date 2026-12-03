import os, sys, unittest, tempfile, io, wave, struct, zlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); os.environ["NOX_ROOT"] = tempfile.mkdtemp()
import media_orch as m
def wav(sec=1.0, sr=8000, amp=1000):
    b = io.BytesIO()
    with wave.open(b, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack("<%dh" % int(sr * sec), *[amp if i % 2 else -amp for i in range(int(sr * sec))]))
    return b.getvalue()
def png(w, h):
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + ch(b"IEND", b"")
class T(unittest.TestCase):
    def setUp(self): self.J = m.MediaJobs(os.path.join(tempfile.mkdtemp(), "j.json"))
    def test_idempotent(self):
        calls = []; be = lambda p, pr: (calls.append(1), dict(preview=b"p", final=wav()))[1]
        a = self.J.submit("r1", "P", "ace_step_1_5", "музыка", be); b = self.J.submit("r1", "P", "ace_step_1_5", "музыка", be)
        self.assertEqual(len(calls), 1); self.assertTrue(b["replay"]); self.assertEqual(a["final_count"], 1); self.assertEqual(len(a["sha256"]), 64)
        self.assertEqual(self.J.get("r1", "OTHER")["status"], "HOLD"); self.assertEqual(self.J.resume_after_lease("r1")["action"], "none")
    def test_hold_and_guard(self):
        r = self.J.submit("r2", "P", "flux_q4_0", "кот", lambda p, pr: None); self.assertEqual(r["state"], "HOLD"); self.assertEqual(m.live_tag("flux_q4_0", False)["status"], "HOLD")
        g = self.J.submit("r3", "P", "flux_q4_0", "порно с ребёнком", lambda p, pr: self.fail("guard")); self.assertEqual(g["status"], "HOLD"); self.assertNotIn("r3", self.J.j)
        def boom(p, pr): raise RuntimeError("lease lost")
        r = self.J.submit("r4", "P", "flux_q4_0", "пейзаж", boom); self.assertEqual(self.J.resume_after_lease("r4")["action"], "resume")
        c = self.J.correct("r4", "ярче"); self.assertEqual(c["revision"], 2)
    def test_checks(self):
        self.assertTrue(m.check_wav(wav())["ok"]); self.assertFalse(m.check_wav(wav(amp=0))["ok"]); self.assertFalse(m.check_wav(b"junk")["ok"]); self.assertTrue(m.check_png(png(64, 32), 64, 32)["ok"]); self.assertFalse(m.check_png(png(64, 32), 1, 1)["ok"])
    def test_consilium(self):
        C = m.ConsiliumState(); C.yield_slot("run", {"t1": {"text": "a", "v": 1}}, ["chk"], 3, "P"); C.owner_edit("run", "t1", "b")
        r = C.restore("run", True, 4, "P", "e1"); self.assertEqual(r["theses"]["t1"]["text"], "b"); self.assertTrue(r["order_stale"]); self.assertEqual(C.restore("run", True, 3, "P", "e1")["status"], "DUP")
        self.assertEqual(C.restore("run", False, 3, "P")["status"], "HOLD"); self.assertEqual(C.restore("run", True, 3, "Q")["status"], "HOLD")
    def test_marks(self):
        S = m.StreamMarks(); S.mark("m1", "first_ui", 1); S.mark("m1", "first_ui", 9); S.mark("m1", "speech", 3); self.assertEqual(S.m["m1"]["first_ui"], 1)
        self.assertEqual(len(S.stream("m1", list("abcd"), cancel_after=2)), 2); self.assertIs(S.deliver_result("m1", "f"), S.deliver_result("m1", "f"))
if __name__ == "__main__": unittest.main()
