"""Integration with patched selfwork.run_task, no real model or service."""
import importlib.util
import json
import pathlib
import sys
import tempfile
import threading
import types
import unittest

def run_selfwork(src,root):
    old=sys.modules.get('common')
    sys.modules['common']=types.SimpleNamespace(ROOT=str(root),STATE=str(root/"state"))
    try:
        spec=importlib.util.spec_from_file_location('fixture_selfwork',src)
        m=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        if old is None: del sys.modules['common']
        else: sys.modules['common']=old

class RuntimeTest(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root=pathlib.Path(scratch.name)
        self.w=run_selfwork(pathlib.Path(STAGED),self.root)
        self.w.TASK_TEAM=True
        self.w.FAST90=True
        self.w.V4=True
        self.w._fast90_allows=lambda m: True
        self.w.yield_gpu=lambda *a,**k: True
        self.w.gpu_leased=lambda: False
        self.w.chat_active=lambda: False
        self.w.banned=lambda _: None
        self.w.read_ctx=lambda *a: ""
        self.calls=[]
        self.fin=[]
        self.leases=[]
        parent=self
        class Admission:
            def __init__(self,*_): pass
            def acquire(self,*a,**k):
                if not k["recheck"](): return None
                parent.leases.append("acquired")
                return types.SimpleNamespace(release=lambda:parent.leases.append("released"))
        self.w.v4=lambda name: types.SimpleNamespace(GpuAdmission=Admission) if name=="worktrees" else None
        self.w.finish=lambda t,ok,info:self.fin.append((ok,info))
        self.w.chat=lambda m,contents:self.answer(contents)
        self.task={"id":"SRV-OPS-006","desc":"Goal and check","type":"code","files":[],
                   "provenance":{"source":"NOX_EXEC_3_CODE_v4","scope":"staging_proposal_only"}}
        self.model={"name":"test_model","model":"test_model","via":"direct","url":"http://127.0.0.1:8193"}

    def answer(self,messages):
        self.calls.append(messages)
        return ("Статус роли\n```python\nvalue = 1\n```",None)

    def test_role_artifacts_written_by_existing_worker_under_each_lease(self):
        self.w.run_task(self.task,self.model,threading.Event())
        self.assertEqual(len(self.calls),3)
        self.assertEqual(self.leases,["acquired","released"]*3)
        out=self.root/"state"/"selfwork"/"out"/self.task["id"]
        team=json.loads((out/"TEAM.json").read_text())
        self.assertEqual([x["role"] for x in team["children"]],["plan","implement","review"])
        self.assertFalse(team["production_applied"])
        self.assertEqual(team["independent_verification"],"NOT_RUN")
        self.assertTrue((out/"role_implement.md").is_file())
        self.assertFalse(json.loads((out/"MANIFEST.json").read_text())["applied"])
        self.assertEqual(self.fin[0][1]["status"],"ready_for_review")
    def test_missing_approved_source_never_dispatches_any_role(self):
        self.task.pop("provenance")
        self.w.run_task(self.task,self.model,threading.Event())
        self.assertEqual(self.calls,[])
        self.assertFalse(self.fin[0][0])

    def test_existing_done_writes_do_not_lose_concurrent_completions(self):
        from concurrent.futures import ThreadPoolExecutor
        w=run_selfwork(pathlib.Path(STAGED),self.root)
        def finish(k):
            w.finish({"id":str(k)},True,{"status":"ready_for_review"})
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(finish,range(25)))
        self.assertEqual(len(json.loads(pathlib.Path(w.DONE).read_text())),25)

if __name__=="__main__":
    STAGED=sys.argv.pop()
    unittest.main()
