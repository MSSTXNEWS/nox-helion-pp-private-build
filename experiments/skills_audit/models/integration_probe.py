"""Reproduce model-readiness and real local API integration gaps without editing the snapshot."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import wave
import numpy as np
import onnxruntime as ort

from native_probe import HERE, SNAPSHOT, DATA, serve, request
from asset_paths import asset_path, output_path

sys.path.insert(0,str(SNAPSHOT/"deploy/razum"))
import roles
models=json.loads((SNAPSHOT/"deploy/model_map.json").read_text())
checks=[]
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    (root/"model.onnx").write_bytes(b"x")
    state=roles.disk_state(str(root))
    fake_model={"name":"corrupt-nli","fn_role":"nli","path":temp,"repo":"fixture/local-only"}
    resolved,report=roles.resolve([fake_model],temp)
    checks.append({"id":"MR-01","method":"roles.disk_state then roles.resolve on one-byte invalid model.onnx",
                   "expected":"unverified local artifact must not assert native readiness",
                   "actual":list(state),"available":report[0]["available"],"resolved_role":resolved,
                   "pass":not report[0]["available"],
                   "scope":"Inventory false positive. This alone does not demonstrate an actual model call succeeds."})


for name,lid in [("qwen3-vl-8b-mmproj","Qwen3-VL-8B-Instruct-Q4_K_M.gguf"),
                 ("ui-tars-1.5-7b-mmproj","UI-TARS-1.5-7B-Q4_K_M.gguf")]:
    entry=next(m for m in models if m["name"]==name)
    match=roles.live_match(entry,[lid])
    checks.append({"id":"MR-02-"+name,"method":"live_match projector with text-weight-only ID",
                   "expected":None,"actual":match,"pass":match is None})

with tempfile.TemporaryDirectory() as temp:
    os.environ["NOX_ROOT"]=temp
    os.environ["NOX_TOPOLOGY"]=str(Path(temp)/"topology.json")
    import common,svod,brain_boot
    for name,key in [("e5","embed"),("rerank","reranker")]:
        with serve(name) as (base,health):
            topo={"by_role":{key:{"name":name,"live_id":name,"live_url":base}}}
            Path(os.environ["NOX_TOPOLOGY"]).write_text(json.dumps(topo))
            common._topo={"mtime":None,"data":{}}
            actual=svod._embed(["query: backup"]) if key=="embed" else svod.stage_rerank("backup",["backup","music"])
            catalog=brain_boot.model_list(base)
            route="/v1/embeddings" if key=="embed" else "/v1/rerank"
            body={"input":["backup"]} if key=="embed" else {"query":"backup","documents":["backup"]}
            status,obj,_=request(base,route,body)
            checks.append({"id":"MR-03-"+name,"method":"real native ONNX HTTP -> topology -> svod",
                           "direct_health":health,"catalog":catalog,"expected":"model result",
                           "actual":actual,"request_route":route,"http":status,
                           "response":obj,"pass":actual is not None and (key!="reranker" or actual[0] is not None)})

# Voice's actual default 30ms input. Keep all write targets in a temporary project.
for m in ("common","cascade"):
    sys.modules.pop(m,None)
sys.path.insert(0,str(SNAPSHOT/"deploy/studii"))
with tempfile.TemporaryDirectory() as temp:
    os.environ["NOX_ROOT"]=temp
    folder=Path(temp)/"models/silero-vad/onnx"
    folder.mkdir(parents=True)
    (folder/"model.onnx").symlink_to(DATA["vad"][0])
    import voice
    vad,tag=voice.make_vad()
    checks.append({"id":"MR-04","method":"voice.make_vad with exact downloaded map filename onnx/model.onnx",
                   "expected":"silero","actual":tag,"pass":tag=="silero"})
    (folder/"silero_vad.onnx").symlink_to(DATA["vad"][0])
    vad,tag=voice.make_vad()
    with wave.open(str(asset_path("vad.speech"))) as audio:
        assert audio.getframerate()==16000 and audio.getnchannels()==1 and audio.getsampwidth()==2
        pcm=audio.readframes(audio.getnframes())
    raw=np.frombuffer(pcm,np.int16).astype(np.float32)/32768
    so=ort.SessionOptions()
    so.intra_op_num_threads=so.inter_op_num_threads=1
    engine=ort.InferenceSession(str(DATA["vad"][0]),so,providers=["CPUExecutionProvider"])
    state=np.zeros((2,1,128),np.float32)
    previous=np.zeros((1,64),np.float32)
    native=[]
    for i in range(0,len(raw)-511,512):
        sample=raw[i:i+512][None]
        out,state=engine.run(None,{"input":np.concatenate([previous,sample],axis=1),
                                  "state":state,"sr":np.array(16000,np.int64)})
        native.append(float(out.reshape(-1)[0])>.5)
        previous=sample[:,-64:]
    observed=[vad.is_speech(pcm[i:i+voice.FRAME*2]) for i in range(0,len(pcm)-voice.FRAME*2+1,voice.FRAME*2)]
    checks.append({"id":"MR-05","method":"voice.make_vad().is_speech on default FRAME=480 from actual speech sample",
                   "tag":tag,"frame_samples":voice.FRAME,"native_512_active":sum(native),
                   "native_512_count":len(native),"actual_active":sum(observed),
                   "actual_count":len(observed),"pass":sum(observed)>0,
                   "note":"512-window direct inference is a runtime control, not window-level human labels."})
output_path("integration_probe_results.json").write_text(json.dumps(checks,indent=2,ensure_ascii=False)+"\n")
print([(x["id"],x["pass"],x.get("actual",x.get("actual_active"))) for x in checks])
