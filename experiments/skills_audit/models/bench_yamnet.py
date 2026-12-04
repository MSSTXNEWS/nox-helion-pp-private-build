from ai_edge_litert.interpreter import Interpreter
from pathlib import Path
from time import perf_counter_ns as now
from zipfile import ZipFile
import hashlib
import json
import os
import platform
import wave
import numpy as np

from asset_paths import asset_path, output_path
weights = asset_path("yamnet.model")
labels = ZipFile(weights).read("yamnet_label_list.txt").decode().splitlines()
start = now()
it = Interpreter(model_path=str(weights), num_threads=1)
it.allocate_tensors()
load_ms = (now() - start) / 1e6
inp, out = it.get_input_details()[0], it.get_output_details()[0]
size = int(inp["shape"][-1])
rate = 16000
clock = np.arange(size)/rate
fixtures = {"silence": np.zeros(size), "sine_440Hz": 0.25*np.sin(2*np.pi*440*clock),
            "white_noise_seed42": 0.15*np.random.default_rng(42).standard_normal(size)}
report = {}
for name, x in fixtures.items():
    x = np.ascontiguousarray(x.astype(np.float32).reshape(inp["shape"]))
    times = []
    for _ in range(21):
        t = now()
        it.set_tensor(inp["index"], x)
        it.invoke()
        scores = it.get_tensor(out["index"]).reshape(-1)
        times.append((now()-t)/1e6)
    idx = np.argsort(-scores,kind="stable")[:4]
    report[name] = {"top": [[labels[i], float(scores[i])] for i in idx],
                    "p50_ms_warm": round(float(np.median(times[1:])),3),
                    "p95_ms_warm": round(float(np.percentile(times[1:],95)),3),
                    "first_ms": round(times[0],3), "input_sha_f32le":hashlib.sha256(x.tobytes()).hexdigest()}
result = {"model_sha256": hashlib.sha256(weights.read_bytes()).hexdigest(),
                  "model_bytes": weights.stat().st_size,
                  "cpu": next((l.split(':')[-1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines()
                               if l.startswith('model name')),platform.machine()),"cpu_threads":1,
                  "litert":"2.1.5","input_shape":inp["shape"].tolist(),"output_shape":out["shape"].tolist(),
                  "init_ms":round(load_ms,3),"measurements":report}
output_path("yamnet_result.json").write_text(json.dumps(result, indent=2)+"\n")
print(json.dumps(result, indent=2))
