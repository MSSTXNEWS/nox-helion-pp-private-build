from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess
import sys
import time

root=Path(__file__).resolve().parent
suite=root.parent/'snapshot/deploy/studii/tests'
def run(file):
    start=time.monotonic()
    try:
        job=subprocess.run([sys.executable,str(root/'run_module.py'),str(file),str(root/(file.stem+'.json'))],
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=90)
        (root/(file.stem+'.log')).write_text(job.stdout)
        return dict(module=file.name,exit=job.returncode,seconds=round(time.monotonic()-start,3))
    except subprocess.TimeoutExpired as e:
        out=e.stdout or b''
        if isinstance(out,bytes):out=out.decode('utf8','replace')
        (root/(file.stem+'.log')).write_text(out)
        return dict(module=file.name,exit="timeout",seconds=90)
with ThreadPoolExecutor(max_workers=3) as pool:
    rows=list(pool.map(run,sorted(suite.glob('test_*.py'))))
(root/'run_summary.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))
