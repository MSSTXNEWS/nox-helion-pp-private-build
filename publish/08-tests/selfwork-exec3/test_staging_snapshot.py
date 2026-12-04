import unittest
from staging_snapshot import snapshot

class StagingSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.md = dict(task_id="T1", canon_id="Canon", source_file_id="opaque-id",
                       base_commit="1"*40, expected="new visible result",
                       failure_example="legacy result persists", acceptance_ids=["A1"],
                       tools=["read_repo"], source_revision="original-revision")
        self.raw = dict(row={"id":"T1", "описание":"Fix", "файлы":"src/model.py",
                             "good_fix":"ONLY VERIFIER", "closed_test":"ONLY VERIFIER"},
                        contract=self.md)
    def test_preview_legacy_norm_aliases_without_exec_or_hidden_answer(self):
        p = snapshot(self.raw)
        self.assertEqual(p["state"], "PROPOSED")
        self.assertEqual(p["solver_view"]["scope"], ["src/model.py"])
        self.assertNotIn("ONLY VERIFIER", str(p))
        self.assertFalse(p["queue_written"])
        self.assertFalse(p["code_executed"])
    def test_duplicates_and_drift(self):
        p = snapshot(self.raw)
        duplicate = snapshot(self.raw | {"previous_packet":p["packet"]})
        changed = snapshot(self.raw | {"contract":self.md | {"source_revision":"another"},
                                       "previous_packet":p["packet"]})
        self.assertEqual(duplicate["change"], "UNCHANGED")
        self.assertEqual(p["run_id"], duplicate["run_id"])
        self.assertEqual(changed["change"], "DRIFT")
        self.assertNotEqual(p["run_id"], changed["run_id"])
    def test_fail_closed(self):
        for row in ({"id":"other"}, {"desc":"conflict"}, {"файлы":"../outside"}):
            with self.assertRaises((ValueError, TypeError)):
                snapshot(self.raw | {"row": self.raw["row"] | row})
        with self.assertRaises(ValueError):
            snapshot(self.raw | {"contract":self.md | {"source_revision":None}})
