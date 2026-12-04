import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from nox_fast_runtime import selection

class FastRuntimeTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        folder=self.root/"selfwork"
        folder.mkdir()
        self.file=folder/"fast90_profile.json"
        self.good=[dict(url=f"http://127.0.0.1:{port}",model=f"coder-{port}",via="direct")
                   for port in (8193,8194,8195)]
        self.payload=dict(expected_profile="pinned",config={},observations=[],
                          routes=[{k:m[k] for k in ("url","model")} for m in self.good])
        self.save()
    def save(self):
        self.file.write_text(json.dumps(self.payload))
        self.file.chmod(0o600)
    def pick(self,cap,models=None,active=False,broker=True,status="READY"):
        return selection(self.root,self.good if models is None else models,
                         active_chat=active,broker_ready=broker,
                         derive=lambda *a,**k:SimpleNamespace(status=status,writer_cap=cap))[0]
    def test_limit_no_redundant_endpoints_or_lazy_loading(self):
        models=[self.good[0],self.good[0],{**self.good[1],"via":"swap"},self.good[2]]
        self.assertEqual(self.pick(2,models),[self.good[0],self.good[2]])
        self.assertEqual(self.pick(1),self.good[:1])
    def test_zeros_stale_priority_and_broker(self):
        self.assertEqual(self.pick(0),[])
        self.assertEqual(self.pick(2,active=True),[])
        self.assertEqual(self.pick(2,broker=False),[])
        self.assertEqual(self.pick(2,status="HOLD"),[])
    def test_public_or_symlink_policy_fails(self):
        self.file.chmod(0o644)
        self.assertEqual(self.pick(2),[])
        self.file.rename(self.root/"elsewhere")
        self.file.symlink_to(self.root/"elsewhere")
        self.assertEqual(self.pick(2),[])

    def test_real_capacity_plan_on_allowed_ready_routes(self):
        import time
        now=int(time.time())
        def row(w,t,passed=True):
            return dict(profile="pinned",writers=w,cpu_tests=t,started_at=now-302,finished_at=now-1,
                        offered_writers=w+2,offered_cpu_tests=t+2,reached_writers=w,reached_cpu_tests=t,
                        chat_samples=3,chat_p95_ms=24 if passed else 101,chat_headroom_mib=64,oom=False,failed_jobs=0)
        self.payload["config"]={"chat_reserve_mib":64,"chat_p95_limit_ms":100}
        self.payload["observations"]=[row(i,0) for i in range(1,4)]+[row(4,0,False),row(0,1),row(0,2),
                                                                       row(0,3,False),row(2,1)]
        self.save()
        self.assertEqual(selection(self.root,self.good,active_chat=False,broker_ready=True)[0],self.good[:2])
