"""Execute each unmodified upstream core test file in its own guarded process."""
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

root=Path(__file__).resolve().parent
tests=root.parent/"snapshot"/"deploy"/"razum"/"tests"
logs=root/"runs"
logs.mkdir(exist_ok=True)
report=[]
for test in sorted(tests.glob("test*.py")):
    target=logs/(test.stem+".json")
    before=perf_counter()
    try:
        process=subprocess.run([sys.executable,"-B",str(root/"worker.py"),str(test),str(target)],
                               cwd=root,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},
                               capture_output=True,text=True,timeout=60)
        (logs/(test.stem+".stdout")).write_text(process.stdout)
        (logs/(test.stem+".stderr")).write_text(process.stderr)
        result=json.loads(target.read_text()) if target.exists() else {"success":False,"error":"no result"}
        result["exit_code"]=process.returncode
    except subprocess.TimeoutExpired as e:
        result={"success":False,"error":"60 second timeout"}
    result["seconds"]=perf_counter()-before
    report.append(result)
    print(test.name,result.get("tests_run",0),result.get("success"),flush=True)
(root/"suite_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({"modules":len(report),"tests":sum(r.get("tests_run",0) for r in report),
                  "failed_modules":[Path(r["test_file"]).name for r in report if not r.get("success")]},ensure_ascii=False))
