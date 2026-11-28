echo "K1: w3_prof3 (read-only)"; N=/workspace/nox; D=$N/ops/dpo
echo ---run1; grep -E "^[0-9:]{8} " $D/relgates_run1.log | cut -c1-120 | head -30
echo ---run2; grep -E "^[0-9:]{8} " $D/relgates_run2.log | cut -c1-120 | head -30
J=$N/judges/judge_service.py; echo "lines=$(wc -l < $J)"; grep -nE "^(async )?def |@app|Semaphore|Lock|threading|ThreadPool|torch.set_num_threads|n_jobs|batch" $J | cut -c1-140 | head -40
cat > /tmp/jt.py <<'P'
import json,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
def j(i):
    r=urllib.request.Request("http://127.0.0.1:8300/judge",json.dumps({"text":"Вопрос: qa_ как дела %d\n\nОтвет: Нормально, спасибо что спросил, чем помочь сегодня? %d"%(i,i),"deep":True,"role":"answer"}).encode(),{"Content-Type":"application/json"})
    t=time.time(); o=json.loads(urllib.request.urlopen(r,timeout=300).read()); return time.time()-t
t=time.time(); a=[j(i) for i in range(3)]; print("serial3 %.1f s each %s"%(time.time()-t,[round(x,1) for x in a]))
t=time.time()
with ThreadPoolExecutor(6) as ex: b=list(ex.map(j,range(10,22)))
print("par6x12 %.1f s each %s"%(time.time()-t,[round(x,1) for x in b]))
P
$N/venv/bin/python -I /tmp/jt.py 2>&1 | tail -4; rm -f /tmp/jt.py
echo END
