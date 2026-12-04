import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import taskpacket as T, v4common as V
SHEET = os.path.join(HERE, "..", "..", "..", "docs", "NOX_EXEC_4_UNIFIED_OPTIMIZATION_v4.md")
def mk(**kw):
    d = dict(sheet_id="X-1", canon_id="X", file_id="fid", revision=None, export_sha256="e1", repo="r/r", base_commit="abcdef1", files=["deploy/a.py"], expected_action="implement",
             allowed_tools=["git"], acceptance_ids=["A1"], constraints=["c"], desc="d"); d.update(kw); return T.build_packet(**d)
class P(unittest.TestCase):
    def setUp(self): self.st = T.Store(tempfile.mkdtemp())
    def test_complete_and_no_invented_revision(self):
        p = mk(export_sha256=None, revision=None); self.assertTrue(any("revision" in w for w in T.validate_packet(p)))
        self.assertEqual(T.validate_packet(mk()), []); self.assertIsNone(mk()["source"]["revision"])
        with self.assertRaises(T.PacketError): self.st.import_packet(p)
    def test_idempotent_import_and_immutability(self):
        p = mk(); a = self.st.import_packet(p); b = self.st.import_packet(mk()); self.assertEqual(a["status"], "created"); self.assertEqual(b["status"], "duplicate")
        self.assertTrue(self.st.verify(p["packet_id"])); f = self.st._file(p["packet_id"]); d = json.load(open(f)); d["desc"] = "tampered"; json.dump(d, open(f, "w"))
        self.assertFalse(self.st.verify(p["packet_id"])); self.assertTrue(T.enqueue(self.st, p) in (True, False))
    def test_same_goal_different_scope_or_acceptance_differ(self):
        self.assertNotEqual(mk(files=["a"])["packet_id"], mk(files=["b"])["packet_id"]); self.assertNotEqual(mk(acceptance_ids=["A1"])["packet_id"], mk(acceptance_ids=["A2"])["packet_id"])
    def test_drift_creates_delta_and_stale_receipt(self):
        p = mk(); self.st.import_packet(p); self.st.link_patch(p["packet_id"], "patch1", code_id="c1", test_id="t1", receipt="r1"); self.assertFalse(self.st.trace("patch1")["stale"])
        self.assertTrue(self.st.check_drift("X-1", "e2")["drift"]); self.assertFalse(self.st.check_drift("X-1", "e1")["drift"])
        r = self.st.import_packet(mk(export_sha256="e2", acceptance_ids=["A1", "A2"])); self.assertEqual(r["status"], "new_version"); self.assertIn("acceptance_ids", r["delta"])
        self.assertTrue(self.st.trace("patch1")["stale"]); self.assertEqual(self.st.get(r["packet_id"])["version"], 2); self.assertEqual(self.st.get(r["packet_id"])["supersedes"], p["packet_id"])
        self.assertTrue(self.st.verify(p["packet_id"]) and self.st.verify(r["packet_id"]))              # старая версия не переписана
        self.assertTrue(self.st.rollback_projection()); self.assertEqual(self.st.active()["X-1"], p["packet_id"])
    def test_permission_carried_only_if_scope_not_widened(self):
        p = mk(permission=dict(granted=True, by="owner")); self.st.import_packet(p)
        r = self.st.import_packet(mk(permission=dict(granted=True, by="owner"), export_sha256="e2")); self.assertEqual(self.st.get(r["packet_id"])["permission"]["carried_from"], p["packet_id"])
        w = self.st.import_packet(mk(permission=dict(granted=True, by="owner"), export_sha256="e3", files=["deploy/a.py", "deploy/b.py"])); self.assertNotIn("carried_from", self.st.get(w["packet_id"])["permission"])
    def test_issue_requires_active_intact(self):
        with self.assertRaises(T.PacketError): self.st.issue("X-1")
        p = mk(); self.st.import_packet(p); self.assertEqual(self.st.issue("X-1")["packet_id"], p["packet_id"])
    @unittest.skipUnless(os.path.exists(SHEET), "sheet not present")
    def test_import_real_card(self):
        res, p = T.import_card_from_sheet(self.st, SHEET, "SRV-SELFWORK-015-V4-01", file_id="1QbdCtVKt4nUSrV5H6UVlJ-ZCSTsKNgdZ", repo="MSSTXNEWS/nox-helion-pp-private-build", base_commit="ce22614dc")
        self.assertEqual(res["status"], "created"); self.assertEqual(p["source"]["export_sha256"], V.sha256_text(open(SHEET, "rb").read())); self.assertIsNone(p["source"]["revision"])
        self.assertEqual(p["canon_line"]["line"], 839); self.assertGreaterEqual(len(p["acceptance_ids"]), 3)
        res2, _ = T.import_card_from_sheet(self.st, SHEET, "SRV-SELFWORK-015-V4-01", file_id="1QbdCtVKt4nUSrV5H6UVlJ-ZCSTsKNgdZ", repo="MSSTXNEWS/nox-helion-pp-private-build", base_commit="ce22614dc")
        self.assertEqual(res2["status"], "duplicate"); self.assertTrue(T.enqueue(self.st, p)); self.assertFalse(T.enqueue(self.st, p)); self.assertIn("## Spec", T.to_spec_md(p))
        q = V.jlines(self.st.P["queue"]); self.assertEqual(q[0]["provenance"]["canon_line"]["line"], 839)
if __name__ == "__main__": unittest.main()
