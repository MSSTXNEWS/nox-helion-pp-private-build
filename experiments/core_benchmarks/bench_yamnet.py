"""One-thread YAMNet smoke test on three generated 16 kHz mono waveforms."""
import argparse
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from ai_edge_litert.interpreter import Interpreter

URL = "https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite"
SIZE = 4126810
SHA = "4d8b4a53282dc83ef04e3e7dbc4fbc98082e34e44ed798e16c3a0cdd4c584faf"


def verified_model(path, download):
    if path.is_file():
        if path.stat().st_size != SIZE:
            raise ValueError(f"unexpected model size: {path}")
        data = path.read_bytes()
    elif download:
        with urlopen(URL, timeout=60) as response:
            data = response.read(SIZE+1)
    else:
        raise FileNotFoundError("Supply --model PATH or fetch the checked artifact with --download.")
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("YAMNet model checksum or size mismatch")
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path.home()/".cache"/"nox-bench"/"yamnet.tflite")
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    verified_model(args.model, args.download)
    with ZipFile(args.model) as archive:
        labels = archive.read("yamnet_label_list.txt").decode().splitlines()
    start = perf_counter_ns()
    interpreter = Interpreter(model_path=str(args.model), num_threads=1)
    interpreter.allocate_tensors()
    init_ms = (perf_counter_ns()-start)/1e6
    inp, out = interpreter.get_input_details()[0], interpreter.get_output_details()[0]
    if (tuple(inp["shape"]) != (15600,) or tuple(out["shape"]) != (1, 521)
            or inp["dtype"] != np.float32 or len(labels) != 521):
        raise ValueError("unexpected YAMNet model interface")
    clock = np.arange(15600)/16000
    fixtures = {
        "silence": np.zeros(len(clock)),
        "sine_440Hz": .25*np.sin(2*np.pi*440*clock),
        "white_noise_seed42": .15*np.random.default_rng(42).standard_normal(len(clock)),
    }
    report = {}
    for name, samples in fixtures.items():
        x = np.ascontiguousarray(samples, dtype=np.float32)
        timings = []
        for _ in range(21):
            start = perf_counter_ns()
            interpreter.set_tensor(inp["index"], x)
            interpreter.invoke()
            scores = interpreter.get_tensor(out["index"]).reshape(-1)
            timings.append((perf_counter_ns()-start)/1e6)
        top = np.argsort(-scores, kind="stable")[:4]
        report[name] = {"top":[[labels[i],float(scores[i])] for i in top],
            "p50_ms_warm":round(float(np.median(timings[1:])),3),
            "p95_ms_warm":round(float(np.percentile(timings[1:],95)),3),
            "first_ms":round(timings[0],3),
            "input_sha_f32le":hashlib.sha256(x.astype("<f4", copy=False).tobytes()).hexdigest()}
    cpu_path = Path("/proc/cpuinfo")
    cpu_lines = cpu_path.read_text().splitlines() if cpu_path.is_file() else []
    cpu = next((l.split(":",1)[1].strip() for l in cpu_lines if l.startswith("model name")),platform.machine())
    print(json.dumps({"model_sha256":SHA,"model_bytes":SIZE,"cpu":cpu,"cpu_threads":1,
        "litert":version("ai-edge-litert"),"input_shape":inp["shape"].tolist(),
        "output_shape":out["shape"].tolist(),"init_ms":round(init_ms,3),"measurements":report},indent=2))


if __name__ == "__main__":
    main()
