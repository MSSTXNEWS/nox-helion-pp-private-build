"""NOX 15 logical model-backed staging workers: offline tests, NO K1 claims."""
import importlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest import mock

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import selfwork as S


class TestFifteenSharedModelWorkers(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        (self.root/"state/selfwork").mkdir(parents=True)
        self.old={k:getattr(S,k) for k in (
            "MULTI15","V4","ROOT","STATE","SW","OUT","QUEUE","WORK","DONE","HOLDS","LOG",
            "code_models","run_task","v4","resource90")}
        S.ROOT=str(self.root);S.STATE=str(self.root/"state")
        S.SW=str(self.root/"state/selfwork")
        S.OUT=S.SW+"/out";S.QUEUE=S.SW+"/queue.jsonl"
        S.WORK=S.STATE+"/nox_work.json"
        S.DONE=S.SW+"/done.json";S.HOLDS=S.SW+"/holds.json";S.LOG=S.SW+"/selfwork.log"
        S.MULTI15=True;S.V4=True
        S._claimed.clear()
        S._ACTIVE.clear()
        S.v4=lambda name: object() if name=="worktrees" else None
        S.resource90=lambda: (True,"FAKE_TEST_RESOURCES_NOT_K1")
        S.code_models=lambda: [dict(name="coder",model="qwen3-coder-30b",url="http://127.0.0.1:8193",via="direct",vram_gb=18)]
    def tearDown(self):
        for k,v in self.old.items():setattr(S,k,v)
        S._claimed.clear();S._ACTIVE.clear()
        self.tmp.cleanup()

    def test_one_loaded_model_15_distinct_slots(self):
        plan=S.worker_plan(S.code_models())
        self.assertEqual(len(plan),15)
        self.assertEqual(len({x["_worker_slot"] for x in plan}),15)
        self.assertEqual(len({x["model"] for x in plan}),1)

    def test_all_live_coding_models_round_robin(self):
        x=S.code_models()+[
            dict(name="glm",model="glm-4.7",url="http://127.0.0.1:8191",via="direct"),
            dict(name="devstral",model="devstral-small",url="http://127.0.0.1:8194",via="direct")]
        out=S.worker_plan(x)
        self.assertEqual(len(out),15)
        self.assertEqual(len({v["model"] for v in out}),3)

    def test_non_generatives_and_remote_endpoints_excluded(self):
        models=S.code_models()+[
            dict(name="qwen3-embed",model="qwen3-embed-4b",url="http://127.0.0.1:8200",via="direct"),
            dict(name="coder-foreign",model="qwen3-coder",url="https://external.test",via="direct")]
        out=S.worker_plan(models)
        self.assertEqual(len(out),15)
        self.assertEqual({x["model"] for x in out},{"qwen3-coder-30b"})

    def test_actual_fifteen_distinct_tasks_staged_atomically(self):
        tasks=[{"id":f"EXISTING-{i:02}","type":"code","desc":f"real queue card {i}","files":[]}
               for i in range(15)]
        Path(S.WORK).write_text(json.dumps({"zadachi_open":tasks}))
        lock=threading.Lock()
        starts=[]
        def fake_process(task,model,stop):
            with lock:starts.append((task["id"],model.get("_worker_slot")))
            time.sleep(.025)
            S.finish(task,True,{"status":"ready_for_review","model":model["name"],
                                "out":"STAGING_FAKE_TEST_ONLY"})
        S.run_task=fake_process
        got=S.cycle()
        self.assertEqual(got["status"],"OK")
        self.assertEqual(len(starts),15)
        self.assertEqual(len(set(x[0] for x in starts)),15)
        self.assertEqual(len({x[1] for x in starts}),15)
        self.assertEqual(len(json.loads((self.root/"state/selfwork/pending_review.json").read_text())),15)
        self.assertFalse(Path(S.DONE).exists())
        receipt=json.loads((self.root/"state/selfwork/runtime_staging15.json").read_text())
        self.assertEqual(receipt["active_task_ids"],[])
        self.assertEqual(receipt["configured_slots"],15)
        self.assertIs(receipt["accepted_by_combank"],False)
        self.assertEqual(got["production_combank_accepted"],False)

    def test_compute90_holds_new_tasks_before_claim(self):
        S.resource90=lambda: (False,"CPU_90PCT_TARGET_REACHED")
        result=S.cycle()
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(result["reason"],"CPU_90PCT_TARGET_REACHED")

    def test_real_resource_probe_refuses_unknown_hardware(self):
        # This test does not impersonate cgroup/nvidia-smi; unknown -> HOLD.
        from unittest.mock import patch
        actual=self.old["resource90"]
        with patch.object(S,"resource90",actual):
            with patch.object(S.os,"statvfs",side_effect=OSError("probe unavailable")):
                ok,reason=S.resource90()
        self.assertFalse(ok)
        self.assertEqual(reason,"RESOURCE_90PCT_METRICS_UNAVAILABLE")

    def test_v4_shared_gpu_admission_is_required(self):
        S.V4=False
        self.assertEqual(S.cycle()["reason"],"MULTI15_REQUIRES_SHARED_GPU_ADMISSION")

    def test_two_process_leases_are_exclusive(self):
        first=S._engine_lock()
        self.assertIsNotNone(first)
        self.assertIsNone(S._engine_lock())
        first.close()
        resumed=S._engine_lock()
        self.assertIsNotNone(resumed)
        resumed.close()

    def test_maximum_concurrency_bounded_to_15(self):
        self.assertEqual(len(S.worker_plan(S.code_models(),parallelism=500)),15)
        self.assertEqual(len(S.worker_plan(S.code_models(),parallelism=1)),1)


if __name__=="__main__":
    unittest.main()
