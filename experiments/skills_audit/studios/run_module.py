"""Run one original test module and record per-test results and code calls."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest

ap = argparse.ArgumentParser()
ap.add_argument("test_file", type=Path)
ap.add_argument("output", type=Path)
args = ap.parse_args()
test_file = args.test_file.resolve()
root = test_file.parents[2]
os.environ["NOX_ROOT"] = tempfile.mkdtemp(prefix="nox-skills-test-")
for key in list(os.environ):
    if key.startswith("NOX_") and key.endswith("_CMD"):
        os.environ.pop(key)
os.environ["NOX_VOICE_DEVICE"] = "cpu"
sys.path.insert(0,str(test_file.parent.parent))

def network_boundary(event, values):
    if event == "socket.connect":
        dest = values[1]
        if isinstance(dest,tuple) and dest[0] not in ("127.0.0.1","::1","localhost"):
            raise PermissionError("test process allows only loopback sockets")
    if event == "socket.getaddrinfo" and values[0] not in ("127.0.0.1","::1","localhost",None):
        raise PermissionError("test process allows only loopback DNS")
sys.addaudithook(network_boundary)

active = {"case": None}
records = []
calls = {}
def profile(frame,event,arg):
    if event != "call":
        return
    filename = frame.f_code.co_filename
    if str(root) not in filename or "/tests/" in filename:
        return
    rel = str(Path(filename).relative_to(root))
    name = rel+"::"+frame.f_code.co_name
    key = active["case"]
    if key is not None:
        calls.setdefault(key,set()).add(name)

class Result(unittest.TextTestResult):
    def startTest(self,test):
        super().startTest(test)
        active["case"]=test.id()
        self.start_time=time.monotonic()
    def stopTest(self,test):
        records.append(dict(id=test.id(),status=getattr(self,"case_status","unknown"),
                            seconds=round(time.monotonic()-self.start_time,6),
                            calls=sorted(calls.get(test.id(),set()))))
        active["case"]=None
        self.case_status="unknown"
        super().stopTest(test)
    def addSuccess(self,test):
        self.case_status="pass"
        super().addSuccess(test)
    def addFailure(self,test,err):
        self.case_status="fail"
        super().addFailure(test,err)
    def addError(self,test,err):
        self.case_status="error"
        super().addError(test,err)
    def addSkip(self,test,reason):
        self.case_status="skip"
        super().addSkip(test,reason)
    def addSubTest(self,test,subtest,err):
        if err is not None:
            self.case_status="fail"
        super().addSubTest(test,subtest,err)

spec=importlib.util.spec_from_file_location(test_file.stem,test_file)
mod=importlib.util.module_from_spec(spec)
sys.modules[test_file.stem]=mod
spec.loader.exec_module(mod)
sys.setprofile(profile)
threading.setprofile(profile)
result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(unittest.defaultTestLoader.loadTestsFromModule(mod))
sys.setprofile(None)
threading.setprofile(None)
out=dict(module=test_file.name,tests_run=result.testsRun,
         failures=[dict(id=str(t),error=trace) for t,trace in result.failures],
         errors=[dict(id=str(t),error=trace) for t,trace in result.errors],
         skipped=[dict(id=str(t),reason=reason) for t,reason in result.skipped],
         tests=records,isolated_state=True,external_network=False)
args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
sys.exit(0 if result.wasSuccessful() else 1)
