import concurrent.futures
import json
from pathlib import Path
import tempfile
import unittest
from queue_import import load_batch,records

HERE=Path(__file__).parent

class Intake(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.sw=self.root/"state"/"selfwork"
        self.sw.mkdir(parents=True)
        self.rows=[{"id":k,"priority":"P0","title":"fixture","goal":"goal","checks":["expected"]}
                   for k in ("SRV-OPS-001","SRV-OPS-002","SRV-OPS-003")]
    def test_duplicates_review_and_blocked_unchanged(self):
        (self.sw/"queue.jsonl").write_text(json.dumps({"id":self.rows[0]["id"]})+"\n")
        (self.sw/"done.json").write_text(json.dumps({self.rows[1]["id"]:{"status":"ready_for_review"}}))
        one=records(self.root,self.rows)
        self.assertEqual((one["added"],one["already_queued"],one["retained_review"]),(1,1,1))
        two=records(self.root,self.rows)
        self.assertEqual((two["added"],two["already_queued"],two["retained_review"]),(0,2,1))
        q=json.loads((self.sw/"queue.jsonl").read_text().splitlines()[-1])
        self.assertEqual(q["id"],self.rows[2]["id"])
        self.assertIn("стейджинге",q["desc"])
        self.assertFalse(two["independent_acceptance_verified"])
    def test_refuses_bad_tail_without_rewrite(self):
        f=self.sw/"queue.jsonl"; raw=b'{"unfinished":'; f.write_bytes(raw)
        with self.assertRaises(ValueError): records(self.root,self.rows)
        self.assertEqual(f.read_bytes(),raw)
    def test_unapproved_or_duplicate_roster_rejected(self):
        p=self.root/"input"
        p.write_text(json.dumps({"schema":"nox.exec3.owner_queue_input.v2","source":"NOX_EXEC_3_CODE_v4",
                                 "tasks":self.rows}))
        self.assertEqual(load_batch(p,{r["id"] for r in self.rows}),self.rows)
        with self.assertRaises(ValueError): load_batch(p,{"SRV-OPS-999"})
