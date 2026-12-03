"""CLI acceptance tests for the NOX project ledger; no network or platform service."""
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from task_control import TaskControl


HERE = Path(__file__).with_name("task_control.py")


def spec(task_id, priority="P1", deps=()):
    return {"id":task_id, "task_id":"old-"+task_id, "test_id":task_id+"-T", "state":"open",
            "title":task_id, "priority":priority, "depends":list(deps), "contract":"Produce a table",
            "acceptance":"Checked amount is exactly 27, unit is EUR"}


def pack(*tasks):
    return {"format":"nox.requirements-change-set/v1", "tasks":list(tasks)}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"

    def cli(self, action, data=None, *, actor="operator", role="owner", ok=True, project="NOX"):
        cmd = [sys.executable, str(HERE), "--project", project, "--root", str(self.root),
               "--actor", actor, "--role", role, action, "--data", json.dumps(data or {})]
        run = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
        result = json.loads(run.stdout)
        self.assertEqual((run.returncode, result["ok"]), (0,True) if ok else (1,False), run.stdout)
        return result["result"] if ok else result["error"]

    def put(self,content):
        data=json.dumps(content).encode()
        (self.root/"artifacts"/"table.json").write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    def bind(self, task, rule=None):
        item=self.cli("show",{"id":task})
        return self.cli("rule",{"id":task,"request_id":"bind"+task, "spec_hash":item["spec_hash"],
                                "rule":rule or {"kind":"json_fields","expected":{"amount":27,"unit":"EUR"}}})

    def test_native_format_atomic_import_updates_and_priority(self):
        a,b,c=spec("A","P2"),spec("B","P0",["A"]),spec("C","P1")
        self.assertEqual(self.cli("import",pack(a,b,c))["inserted"],3)
        self.assertEqual(self.cli("import",pack(a,b,c))["unchanged"],3)
        best=self.cli("next",role="viewer")["next"]
        self.assertEqual((best["id"],best["effective_priority"]),("A","P0"))
        self.assertEqual(self.cli("claim",{"id":"B","request_id":"b"},ok=False),"blocked")
        self.assertEqual(self.cli("import",pack(spec("D"),dict(a,title="changed")),ok=False),"spec_conflict")
        self.assertEqual(self.cli("show",{"id":"D"},ok=False),"not_found")
        self.assertEqual(self.cli("import",pack(spec("E",deps=["missing"])),ok=False),"missing_dependency")
        self.assertEqual(self.cli("import",pack(spec("X",deps=["Y"]),spec("Y",deps=["X"])),ok=False),"dependency_cycle")
        self.assertEqual(self.cli("import",pack(dict(spec("E"),state="done")),ok=False),"invalid")
        self.assertEqual(self.cli("status",project="Other",ok=False),"scope")
        self.assertEqual(self.cli("claim",{"request_id":"X"},role="viewer",ok=False),"forbidden")

    def test_claim_fencing_idempotency_restart_and_verified_result(self):
        self.cli("import",pack(spec("A","P2"),spec("B","P0",["A"])))
        self.bind("A")
        claim={"request_id":"claim1","id":"A"}
        first=self.cli("claim",claim,role="worker")
        again=self.cli("claim",claim,role="worker")
        self.assertEqual(first["lease"],again["lease"])
        self.assertTrue(again["lease_current"])
        self.assertEqual(self.cli("claim",{**claim,"id":"B"},role="worker",ok=False),"idempotency_conflict")
        with ThreadPoolExecutor(max_workers=2) as pool:
            second=list(pool.map(lambda n:self.cli("claim",{"request_id":n,"id":"A"},actor=n,role="worker",ok=False),["w1","w2"]))
        self.assertEqual(second,["not_ready","not_ready"])
        self.cli("stop",{"request_id":"stop1"})
        self.assertIsNone(self.cli("next")["next"])
        self.cli("resume",{"request_id":"resume1"})
        self.assertFalse(self.cli("claim",claim,role="worker")["lease_current"])
        failed={"request_id":"finish","id":"A","lease":first["lease"],"artifact":"table.json"}
        self.assertEqual(self.cli("complete",failed,role="worker",ok=False),"stale_lease")
        current=self.cli("claim",{"request_id":"claim2"},role="worker")
        finish={**failed,"lease":current["lease"],"sha256":self.put({"amount":28,"unit":"EUR"})}
        self.assertEqual(self.cli("complete",finish,role="worker",ok=False),"acceptance_failed")
        finish["sha256"]=self.put({"amount":27,"unit":"EUR"})
        self.assertEqual(self.cli("complete",{**finish,"sha256":"0"*64},role="worker",ok=False),"digest_mismatch")
        self.assertEqual(self.cli("complete",{**finish,"artifact":"../table.json"},role="worker",ok=False),"scope")
        self.assertEqual(self.cli("complete",finish,role="worker")["state"],"done")
        self.assertTrue(self.cli("complete",finish,role="worker")["replayed"])
        self.assertEqual(self.cli("status")["accepted"],1)
        self.assertEqual(self.cli("show",{"id":"A"})["evidence"]["sha256"],finish["sha256"])
        self.assertEqual(self.cli("next")["next"]["id"],"B")

    def test_only_one_concurrent_winner_and_held_task_requires_resume(self):
        self.cli("import",pack(dict(spec("A"),state="hold")))
        self.assertIsNone(self.cli("next")["next"])
        self.cli("resume",{"id":"A","request_id":"admit"})
        def race(actor):
            cmd=[sys.executable,str(HERE),"--root",str(self.root),"--project","NOX","--actor",actor,
                 "--role","worker","claim","--data",json.dumps({"id":"A","request_id":"race"})]
            return json.loads(subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(race,["alice","bob"]))
        self.assertEqual(sum(o["ok"] for o in results),1)
        who,won=next((a,o["result"]) for a,o in zip(["alice","bob"],results) if o["ok"])
        self.assertEqual(self.cli("complete",{"id":"A","request_id":"finish","lease":won["lease"]},actor=who,role="worker",ok=False),"needs_verifier")
        self.assertEqual(self.cli("renew",{"id":"A","request_id":"renew","lease":won["lease"]},actor="third",role="worker",ok=False),"stale_lease")

    def test_native_receipt_and_artifact_are_both_required(self):
        self.cli("import",pack(spec("A")))
        self.bind("A",{"kind":"native_verified","native_id":"host-card"})
        lease=self.cli("claim",{"id":"A","request_id":"c"},actor="w",role="worker")["lease"]
        sha=self.put({"amount":27,"unit":"EUR"})
        payload={"id":"A","lease":lease,"artifact":"table.json","sha256":sha,"request_id":"finish"}
        self.assertEqual(self.cli("complete",payload,actor="w",role="worker",ok=False),"native_unavailable")
        class RunnerFixture:
            def state(self,tid):
                return {"card":{"id":tid,"verify":[{"kind":self.check_kind}]}}
            def receipt(self,task_id,write=False):
                if write:
                    raise AssertionError("read-only native adapter performed a write")
                return {"task_id":task_id,"status":"done","live_verify":{"ok":True},"journal":{"head":"head"},
                        "steps":[{"status":"done","post_sha":self.artifact_sha}]}
        runner=RunnerFixture()
        api=TaskControl(self.root,"NOX",runner=runner)
        runner.check_kind="cmd_ok"
        self.assertEqual(api.dispatch("native_status",{"id":"A"},actor="user",role="viewer")[0],403)
        runner.check_kind="file_sha"
        runner.artifact_sha="0"*64
        self.assertEqual(api.dispatch("complete",payload,actor="w",role="worker")[1]["error"],"acceptance_failed")
        runner.artifact_sha=sha
        self.assertEqual(api.dispatch("native_status",{"id":"A"},actor="user",role="viewer")[1]["result"]["native_id"],"host-card")
        self.assertEqual(api.dispatch("complete",payload,actor="w",role="worker")[0],200)
        self.assertEqual(self.cli("show",{"id":"A"})["native_evidence"]["native_task"],"host-card")

    def test_pending_completion_can_be_stopped_and_expired_lease_can_be_reclaimed(self):
        self.cli("import",pack(spec("A")))
        self.bind("A",{"kind":"native_verified","native_id":"existing"})
        lease=self.cli("claim",{"id":"A","request_id":"short","lease_seconds":1},role="worker")["lease"]
        time.sleep(1.1)
        reissued=self.cli("claim",{"id":"A","request_id":"new"},role="worker")["lease"]
        self.assertNotEqual(lease,reissued)
        self.assertFalse(self.cli("claim",{"id":"A","request_id":"short","lease_seconds":1},role="worker")["lease_current"])
        sha=self.put({"amount":27,"unit":"EUR"})
        class SlowVerifier:
            def state(_,tid):
                return {"card":{"id":tid,"verify":[{"kind":"file_sha"}]}}
            def receipt(_,tid,write=False):
                # A separate process must be able to STOP during verification, before fixation.
                self.cli("stop",{"request_id":"during_verify"})
                return {"task_id":tid,"status":"done","live_verify":{"ok":True},"journal":{"head":"ok"},
                        "steps":[{"status":"done","post_sha":sha}]}
        api=TaskControl(self.root,"NOX",runner=SlowVerifier())
        status, reply=api.dispatch("complete",{"id":"A","request_id":"end","lease":reissued,"sha256":sha,
                                               "artifact":"table.json"},actor="operator",role="worker")
        self.assertEqual((status,reply["error"]),(409,"stopped"))
        self.assertEqual(self.cli("status")["accepted"],0)


if __name__ == "__main__":
    unittest.main()
