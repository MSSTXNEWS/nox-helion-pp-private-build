"""Compare NOX's exact audio wrapper with the publisher's preprocessing on fixed synthetic audio."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import hashlib

import numpy as np
from transformers import WhisperFeatureExtractor
import onnxruntime as ort

HERE=Path(__file__).resolve().parent
from asset_paths import asset_path, output_path, SNAPSHOT
WEIGHTS=asset_path("smart_turn.model")
source=SNAPSHOT/"deploy/cpu_serve/turn_detect.py"
os.environ["NOX_SMART_TURN"]=str(WEIGHTS)
spec=importlib.util.spec_from_file_location("pinned_turn",source)
nox=importlib.util.module_from_spec(spec)
spec.loader.exec_module(nox)
so=ort.SessionOptions()
so.intra_op_num_threads=so.inter_op_num_threads=1
session=ort.InferenceSession(str(WEIGHTS),so,providers=["CPUExecutionProvider"])
extractor=WhisperFeatureExtractor(chunk_length=8)
cases=json.loads(asset_path("smart_turn.corpus").read_text())
for row in cases:
    audio=np.load(asset_path("smart_turn."+row["key"]), allow_pickle=False)
    # Author's documented left padding and normalization.
    clipped=audio[-128000:]
    padded=np.pad(clipped,(max(0,128000-len(clipped)),0))
    expected=extractor(padded,sampling_rate=16000,return_tensors="np",
                       padding="max_length",max_length=128000,truncation=True,
                       do_normalize=True).input_features.astype(np.float32)
    reference=float(session.run(None,{"input_features":expected})[0].reshape(-1)[0])
    t=time.perf_counter()
    actual=nox.turn_complete(audio)
    row["nox_ms"]=round((time.perf_counter()-t)*1000,3)
    row["nox"]=actual
    row["publisher_p"]=reference
    row["publisher_expected_match"]=(reference>0.5)==bool(row["expected"])
    row["nox_expected_match"]=actual is not None and actual["complete"]==bool(row["expected"])
    row["difference"]=abs(reference-actual["p"]) if actual else None
result={"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
        "weights_sha256":hashlib.sha256(WEIGHTS.read_bytes()).hexdigest(),
        "weights_bytes":WEIGHTS.stat().st_size,"case_origin":"synthetic RU/ES speech, paired ends and mid-sentence truncations",
        "cases":cases,"correct_nox":sum(c["nox_expected_match"] for c in cases),
        "correct_publisher":sum(c["publisher_expected_match"] for c in cases),
        "max_probability_difference":max(c["difference"] for c in cases)}
output_path("smart_turn_results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print({k:v for k,v in result.items() if k!="cases"})
print([(c["key"],round(c["nox"]["p"],4),round(c["publisher_p"],4),c["nox_expected_match"]) for c in cases])
