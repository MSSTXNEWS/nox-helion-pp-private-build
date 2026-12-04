"""One-thread CPU benchmark for a pinned complete FP32 Chronos-Bolt-Tiny export."""
import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen

import numpy as np
import onnxruntime as ort

REPO = "TSFM-ai/chronos-bolt-tiny-onnx-browser"
REV = "0feaee0c7c2919f78e63a843136d1f21aa984eff"
FILES = {
    "model.onnx": ("5e257134adfec08f7e26fb8771fd91e6a14c184c57b5353d0bfed3400aa23a23", 34801999),
    "reference-cases.json": ("fe93506260ecc24c132ad012026a205ab9b90611b1716b125b255b5d716e5925", 123656),
}
UPSTREAM = "amazon/chronos-bolt-tiny@a0e552de83495b5c28c14c71c374f3e33280b340"
HORIZON = 16
KINDS = ("stationary", "seasonal_24", "trend", "last_input_spike", "unknown_future_step")
METHODS = ("chronos_q50", "last", "median24", "seasonal_naive24")

def verify(directory, download):
    directory.mkdir(parents=True, exist_ok=True)
    for name, (digest, size) in FILES.items():
        path = directory / name
        if not path.exists() and download:
            url = f"https://huggingface.co/{REPO}/resolve/{REV}/{name}"
            payload = urlopen(url, timeout=60).read(size+1)
            if len(payload) != size or hashlib.sha256(payload).hexdigest() != digest:
                raise ValueError("download hash mismatch: " + name)
            path.write_bytes(payload)
        if path.stat().st_size != size or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("local hash mismatch: " + name)

def make_series(kind, seed):
    rng = np.random.default_rng(seed)
    t = np.arange(512 + HORIZON)
    series = rng.uniform(10, 15) + rng.normal(0, 0.45, len(t))
    if kind == "seasonal_24":
        series += 3.5*np.sin(2*np.pi*t/24+rng.uniform(-np.pi, np.pi))
    if kind == "trend":
        series += rng.choice([-1,1]) * rng.uniform(.03,.09)*t
    if kind == "last_input_spike":
        series[511] += rng.choice([-1,1])*12
    if kind == "unknown_future_step":
        series[512:] += rng.choice([-1,1])*6
    return series[:512].astype(np.float32),series[512:]

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cache",type=Path,default=Path.home()/".cache"/"nox-bench"/"chronos")
    p.add_argument("--download",action="store_true")
    p.add_argument("--result",type=Path,default=Path("runs")/"chronos_result.json")
    args = p.parse_args()
    verify(args.cache,args.download)
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=opts.inter_op_num_threads=1
    opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    start=perf_counter()
    sess=ort.InferenceSession(str(args.cache/"model.onnx"),opts,providers=["CPUExecutionProvider"])
    load_ms=(perf_counter()-start)*1000
    def predict(x):
        q=sess.run(["quantile_preds"],{"context":np.asarray(x,np.float32).reshape(1,512)})[0][0]
        if q.shape != (9, 64) or not np.isfinite(q).all():
            raise ValueError("invalid quantile output")
        return q
    refs=json.loads((args.cache/"reference-cases.json").read_text())
    first_ms=None
    ref_diffs={}
    for case in refs:
        start=perf_counter()
        q=predict(case["input"])
        if first_ms is None:
            first_ms=(perf_counter()-start)*1000
        ref_diffs[case["name"]]=float(abs(q-np.asarray(case["forecast"])).max())
    if max(ref_diffs.values())>.0002: raise ValueError("reference mismatch")
    rows=[]; elapsed=[]
    for i,kind in enumerate(KINDS):
        for j in range(12):
            seed=202612030+i*100+j
            x,y=make_series(kind,seed)
            start=perf_counter()
            q=predict(x)[:,:HORIZON]
            elapsed.append((perf_counter()-start)*1000)
            forecasts=(q[4],x[-1],np.median(x[-24:]),x[-24:-24+HORIZON])
            errs={name:float(np.mean(abs(f-y))) for name,f in zip(METHODS,forecasts)}
            rows.append({"kind":kind,"seed":seed,"mae":errs,"q10_q90_coverage":float(np.mean((q[0]<=y)&(y<=q[-1]))), "q10_q90_width":float(np.mean(q[-1]-q[0]))})
    def summarize(selected):
        return {**{m:round(float(np.mean([v["mae"][m] for v in selected])),4) for m in METHODS},**{k:round(float(np.mean([v[k] for v in selected])),4) for k in ["q10_q90_coverage","q10_q90_width"]}}
    cpu_path = Path("/proc/cpuinfo")
    cpu_info = cpu_path.read_text().splitlines() if cpu_path.exists() else []
    cpu=next((l.split(":",1)[1].strip() for l in cpu_info if l.startswith("model name")), platform.processor() or platform.machine())
    result={"upstream":UPSTREAM,"export":f"{REPO}@{REV}","files":FILES,"context":512,"horizon":HORIZON,"series_count":len(rows),"future_points":len(rows)*HORIZON,"cpu":cpu,"available_cpus":(len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else os.cpu_count()),"providers":sess.get_providers(),"ort":ort.__version__,"threads_intra_inter":[1,1],"load_ms":load_ms,"first_ms":first_ms,"warm_p50_p95_ms":np.quantile(elapsed,[.5,.95]).tolist(),"reference_max_diff":ref_diffs,"by_family":{k:summarize([r for r in rows if r["kind"]==k]) for k in KINDS},"overall":summarize(rows),"per_series":rows}
    args.result.parent.mkdir(parents=True,exist_ok=True)
    args.result.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ["per_series","files"]},indent=2))
if __name__=="__main__": main()
