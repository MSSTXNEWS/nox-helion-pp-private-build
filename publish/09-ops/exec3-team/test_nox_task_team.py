import json
import threading
import unittest
from nox_task_team import run_team

class Team(unittest.TestCase):
    def test_six_roles_are_logical_one_model_and_bound_to_parent(self):
        calls=[]
        def ask(messages):
            calls.append(messages)
            return "proposal-"+str(len(calls)),None
        result=run_team("SRV-OPS-001","Goal, check", "one-resident-model",ask,roles=6)
        self.assertEqual(len(result["children"]),6)
        self.assertEqual(len({t["child_id"] for t in result["children"]}),6)
        self.assertEqual({t["parent_task_id"] for t in result["children"]},{"SRV-OPS-001"})
        self.assertEqual(result["model_count"],1)
        self.assertEqual(result["independent_verification"],"NOT_RUN")
        self.assertFalse(result["production_applied"])
        self.assertEqual(json.loads(calls[2][1]["content"])["draft_as_data"],"proposal-2")
    def test_failure_does_not_replace_role_with_fake_result(self):
        calls=[]
        def ask(_):
            calls.append(1)
            return ("plan",None) if len(calls)==1 else (None,"failure")
        result=run_team("t2","Goal","m",ask)
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(len(calls),2)
        self.assertNotIn("artifacts",result)
    def test_cancel_before_first_or_immediately_after_call(self):
        stop=threading.Event()
        stop.set()
        def ask(_):
            self.fail("cancelled task should not call model")
        self.assertEqual(run_team("t3","Goal","m",ask,stop=stop)["children"],[])
        stop.clear()
        def toggle(_):
            stop.set()
            return "1",None
        self.assertEqual(run_team("t3","Goal","m",toggle,stop=stop)["status"],"HOLD")
    def test_cannot_inflate_team(self):
        with self.assertRaises(ValueError):
            run_team("t3","Goal","m",lambda _:("1",None),roles=7)
