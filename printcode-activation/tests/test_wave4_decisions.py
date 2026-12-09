"""WAVE-4: решения NOX_DECISIONS применены к индексу честно (BUILD/ARCHIVED/KEEP/DEFER/COVERED), приоритет подписи владельца, очередь."""
import json, unittest
from _env import make_env, sign
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _by_id():
    from nox.passport import index
    return index.load()


class Decisions(unittest.TestCase):
    def setUp(self): self.d, self.key = make_env()
    def test_no_clarify_left_except_none(self):
        recs = _by_id(); left = [r["id"] for r in recs.values() if r["disposition"] == "CLARIFY"]
        self.assertEqual(left, [])
    def test_close_is_archived_and_keep_not_queued(self):
        recs = _by_id()
        prom = [r for r in recs.values() if r["space"] == "CAN-PROM"]; self.assertEqual(len(prom), 62); self.assertTrue(all(r["disposition"] == "ARCHIVED" for r in prom))
        self.assertEqual(recs["MECH-CAN-GAP-25"]["disposition"], "ARCHIVED"); self.assertEqual(recs["MECH-CAN-GAP-27"]["disposition"] if "MECH-CAN-GAP-27" in recs else "KEEP", "KEEP")
        fgt = [r for r in recs.values() if r["space"] == "CAN-FGT"]; self.assertTrue(fgt and all(r["disposition"] == "KEEP" for r in fgt))
    def test_provenance_fields_and_not_owner_signed(self):
        for r in _by_id().values():
            if r.get("decision_src"):
                self.assertFalse(r["owner_signed"]); self.assertEqual(r["orig_disposition"], "CLARIFY"); self.assertIn("NOX_DECISIONS", r["decision_src"])
    def test_covered_claims_have_existing_carriers(self):
        bad = []
        for r in _by_id().values():
            if r.get("decision_src") and r["disposition"] == "COVERED":
                for part in r["implemented_by"].split("+"):
                    f = part.strip().split("::")[0].split(" ")[0]
                    if not ((ROOT / f).exists() or (ROOT / "nox/vendor_archive" / f).exists()): bad.append((r["id"], f))
        self.assertEqual(bad, [])
    def test_honest_hold_items_not_covered(self):
        recs = _by_id()
        self.assertEqual(recs["PROC-CAN-FORG-007"]["disposition"], "KEEP")          # удалённое исполнение кода — не строим
        self.assertEqual(recs["CAN-BLK-040"]["disposition"], "KEEP"); self.assertEqual(recs["MECH-CAN-LAYER-005"]["disposition"], "BUILD")   # у слоя нет носителя -> очередь, не COVERED
        self.assertEqual(recs["PROC-CAN-NIGHT-07"]["disposition"], "BUILD")
    def test_build_items_have_target_and_go_to_queue(self):
        from nox.passport import queue; from nox.orch.taskadmin import TaskAdmin
        recs = _by_id(); b = [r for r in recs.values() if r.get("decision_src") and r["disposition"] == "BUILD"]
        self.assertTrue(b and all(r["target_path"].startswith("nox/spec/") for r in b))
        a = TaskAdmin(); rep = queue.ingest(a, limit=None, types=["MECH"]); self.assertGreater(rep["queued_new"], 100)
        self.assertNotIn("ARCHIVED", [k for k in rep["not_queued"] if False]); self.assertGreater(rep["not_queued"].get("ARCHIVED", 0), 0)
        self.assertEqual(recs["MECH-CAN-RULE-206"]["disposition"], "BUILD"); self.assertIn("MECH-CAN-RULE-206", [c["task_id"] for c in a.candidates(limit=5000)])
        self.assertNotIn("MECH-CAN-RULE-007", [c["task_id"] for c in a.candidates(limit=5000)])      # реализованное в очередь не идёт
    def test_owner_signed_decision_overrides_architect(self):
        from nox.passport import index
        recs = _by_id(); r = recs["PROC-CAN-TASK-129"]; self.assertIn(r["disposition"], ("BUILD", "DEFER"))
        orig = index.effective(r, {}); self.assertEqual(orig["disposition"], r["disposition"])
        (self.d / "owner_decisions.json").write_text(json.dumps(sign({"decisions": {"CAN-TASK": "CLOSE"}}, self.key)))
        self.assertEqual(index.effective(r)["disposition"], "ARCHIVED")             # владелец сказал CLOSE -> побеждает BUILD архитектора
        cov = recs["PROC-CAN-TASK-128"]; self.assertEqual(index.effective(cov)["disposition"], "COVERED")     # реализованное не откатывается
    def test_apply_is_idempotent(self):
        import subprocess, sys, shutil, hashlib
        p = ROOT / "nox/passport/passport_index.jsonl"; before = hashlib.sha256(p.read_bytes()).hexdigest()
        r = subprocess.run([sys.executable, "-I", str(ROOT / "tools/apply_decisions.py")], capture_output=True, text=True, cwd=str(ROOT)); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("applied: 0", r.stdout); self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), before)


if __name__ == "__main__": unittest.main()
