"""Run one upstream unittest module with temporary state and loopback fixtures."""
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import traceback
import unittest

test_path = Path(sys.argv[1]).resolve()
result_path = Path(sys.argv[2]).resolve()
state_parent = result_path.parent / "temporary"
state_parent.mkdir(parents=True, exist_ok=True)
os.environ["TMPDIR"] = str(state_parent)
tempfile.tempdir = str(state_parent)
for key in list(os.environ):
    if key.startswith("NOX_"):
        del os.environ[key]
staging = tempfile.TemporaryDirectory(prefix=test_path.stem+"_",dir=state_parent)
state_root = Path(staging.name)
os.environ["NOX_ROOT"] = str(state_root)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
(state_root/"state").mkdir()
sys.dont_write_bytecode=True
fixture_ports=set()
network_attempts=[]
original_bind=socket.socket.bind

def local_bind(sock,address):
    if isinstance(address,tuple) and address[0] not in ("127.0.0.1","localhost","::1"):
        raise PermissionError("test fixture must bind loopback")
    original_bind(sock,address)
    if isinstance(address,tuple):
        fixture_ports.add(sock.getsockname()[1])

socket.socket.bind=local_bind

def guard(event,args):
    if event=="socket.connect":
        target=args[1]
        if (isinstance(target,tuple) and target[0] in ("127.0.0.1","localhost","::1")
                and target[1] in fixture_ports):
            return
        network_attempts.append({"kind":"network", "target":repr(target)})
        raise OSError("isolated test permits only its own loopback fixtures")
    if event == "subprocess.Popen":
        executable, argv, cwd, environment = args
        if (executable == sys.executable and len(argv) == 4 and argv[1:3] == ["-I", "-c"]
                and environment == {} and cwd
                and Path(cwd).resolve().is_relative_to(state_parent)):
            return
    if event in ("subprocess.Popen","os.system","os.exec","os.posix_spawn"):
        network_attempts.append({"kind":"process", "event":event})
        raise PermissionError("external command disabled in isolated core audit")
sys.addaudithook(guard)

class Result(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.records=[]
    def addSuccess(self,test):
        self.records.append({"id":test.id(),"status":"passed"})
        super().addSuccess(test)
    def addFailure(self,test,error):
        self.records.append({"id":test.id(),"status":"failed","error":self._exc_info_to_string(error,test)})
        super().addFailure(test,error)
    def addError(self,test,error):
        self.records.append({"id":test.id(),"status":"error","error":self._exc_info_to_string(error,test)})
        super().addError(test,error)
    def addSkip(self,test,reason):
        self.records.append({"id":test.id(),"status":"skipped","reason":reason})
        super().addSkip(test,reason)
    def addExpectedFailure(self,test,error):
        self.records.append({"id":test.id(),"status":"expected_failure"})
        super().addExpectedFailure(test,error)
    def addUnexpectedSuccess(self,test):
        self.records.append({"id":test.id(),"status":"unexpected_success"})
        super().addUnexpectedSuccess(test)

report={"test_file":str(test_path),"model_weights_used":False,"isolation":"fresh-process; temporary-NOX_ROOT; only owned-loopback","cases":[]}
try:
    spec=importlib.util.spec_from_file_location(test_path.stem,test_path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    suite=unittest.defaultTestLoader.loadTestsFromModule(module)
    result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(suite)
    report.update(tests_run=result.testsRun,cases=result.records,success=result.wasSuccessful())
except BaseException:
    report.update(success=False,import_error=traceback.format_exc())
finally:
    report["blocked_external_attempts"]=network_attempts
    result_path.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    staging.cleanup()
sys.exit(0 if report.get("success") else 1)
