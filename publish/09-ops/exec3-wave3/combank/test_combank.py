import concurrent.futures
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from combank import ingest, reflect, retrieve

def row(n=1, **kw):
    d=dict(id=f"e{n}",task_id="t",spec_id="s",kind="verified",applies=["receipt"],excludes=["public"],
           cause="lost ACK",patch_ref="repo:fixed",outcome="pass",model_role="verifier",
           runtime_ms=2,cost_micros=0,review_receipt="r:1",evidence=["sha:123"],supersedes=None)
    d.update(kw)
    return d

def trusted(event):
    return event["review_receipt"] == "r:1" and event["evidence"] == ["sha:123"]

class Combank(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.bank=Path(self.temp.name)/"kombank.json"

    def test_proposal_and_unverified_result_never_retrieved(self):
        self.assertTrue(ingest(self.bank,row(kind="proposed",outcome=None)))
        self.assertEqual(retrieve(self.bank,["receipt"]),[])
        with self.assertRaises(ValueError):
            ingest(self.bank,row(2,review_receipt="ready_for_review"),verify=trusted)

    def test_verified_scope_and_supersession(self):
        ingest(self.bank,row(),verify=trusted)
        self.assertEqual(retrieve(self.bank,["receipt","new vendor"])[0]["id"],"e1")
        self.assertEqual(retrieve(self.bank,["receipt","public"]),[])
        ingest(self.bank,row(2,applies=["other"],supersedes="e1"),verify=trusted)
        self.assertEqual(retrieve(self.bank,["receipt"]),[])
        self.assertEqual(retrieve(self.bank,["other"])[0]["id"],"e2")

    def test_shared_writer_keeps_sections_and_full_history(self):
        self.bank.write_text('{"existing":{"flag":true}}')
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            jobs=[pool.submit(ingest,self.bank,row(i),verify=trusted) for i in range(56)]
            jobs += [pool.submit(reflect,self.bank,{"note":i}) for i in range(10)]
            for j in jobs: j.result()
        d=json.loads(self.bank.read_text())
        self.assertEqual(d["existing"],{"flag":True})
        self.assertEqual(len(d["само_осознание"]),10)
        self.assertEqual(len(d["selfwork_lessons_v1"]["history"]),56)
        self.assertEqual(len(d["selfwork_lessons_v1"]["recent"]),50)

    def test_duplicate_invalid_json_and_write_failure_visible(self):
        self.assertTrue(ingest(self.bank,row(),verify=trusted))
        self.assertFalse(ingest(self.bank,row(),verify=trusted))
        with self.assertRaises(ValueError):
            ingest(self.bank,row(cause="changed"),verify=trusted)
        before=self.bank.read_bytes()
        with patch("combank.os.replace",side_effect=OSError("test")), self.assertRaises(OSError):
            reflect(self.bank,{"no":"replace"})
        self.assertEqual(self.bank.read_bytes(),before)
        self.bank.write_text("invalid json")
        with self.assertRaises(ValueError):
            reflect(self.bank,{})

if __name__=="__main__":
    unittest.main()
