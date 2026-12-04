"""Audit exact pinned HTTP and audio-library entry points using already available CPU weights."""
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import numpy as np
import onnxruntime as ort

HERE = Path(__file__).resolve().parent
from asset_paths import asset_path, output_path, SNAPSHOT

SERVER = SNAPSHOT / "deploy/cpu_serve/onnx_role.py"
KINDS = {"e5": "embed", "rerank": "score", "nli": "score", "sentiment": "score", "vad": "infer"}
DATA = {name: (asset_path(name + ".model", verify=False),
               asset_path(name + ".tokenizer", verify=False) if name != "vad" else None, role)
        for name, role in KINDS.items()}

RETRIEVAL = [
    ("Где хранится резервная копия проекта?", "Резервная копия проекта хранится на отдельном диске.", "Синий автобус прибыл на остановку."),
    ("Как остановить работающую задачу?", "Чтобы остановить задачу, нажмите кнопку STOP.", "Токенизация делит предложения на части."),
    ("¿Dónde se guarda la copia del proyecto?", "La copia del proyecto se guarda en un disco externo.", "El tren sale a las ocho."),
    ("¿Cómo detener una tarea activa?", "Pulsa el botón STOP para detener la tarea activa.", "La lluvia empezó esta mañana."),
    ("Как проверить скачанные веса?", "Para verificar los pesos descargados, compara su SHA-256.", "Para reservar mesa, llama al restaurante."),
    ("¿Cómo recuperar el archivo?", "Восстановить файл можно из резервной копии.", "Новый монитор установлен на столе."),
]
NLI = [
    ("ru_entail", "Собака спит на ковре.", "На ковре спит животное.", 1),
    ("ru_reverse", "Животное спит на ковре.", "На ковре спит собака.", 0),
    ("ru_negation", "Собака не спит.", "Собака спит.", 0),
    ("ru_same_number", "В архиве 5 файлов.", "В архиве 5 файлов.", 1),
    ("ru_diff_number", "В архиве 5 файлов.", "В архиве 7 файлов.", 0),
    ("ru_sender", "Анна отправила письмо Борису.", "Борис отправил письмо Анне.", 0),
    ("ru_temporal", "Вчера сервер работал.", "Сегодня сервер работает.", 0),
    ("es_entail", "Un perro duerme en la alfombra.", "Un animal duerme en la alfombra.", 1),
    ("es_reverse", "Un animal duerme.", "Un perro duerme.", 0),
    ("es_negation", "El perro no duerme.", "El perro duerme.", 0),
    ("es_number", "Hay 5 archivos.", "Hay 7 archivos.", 0),
    ("cross_entail", "Собака спит.", "Un animal duerme.", 1),
]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def request(base, route, payload=None):
    raw = None if payload is None else json.dumps(payload).encode()
    req = Request(base + route, data=raw, headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        with urlopen(req, timeout=30) as resp:
            code, data = resp.status, resp.read()
    except HTTPError as exc:
        code, data = exc.code, exc.read()
    return code, json.loads(data), round((time.perf_counter()-start)*1000,3)

@contextmanager
def serve(name):
    model, tokenizer, role = DATA[name]
    asset_path(name + ".model")
    if tokenizer is not None:
        asset_path(name + ".tokenizer")
    with tempfile.TemporaryDirectory(prefix="nox-model-http-") as directory:
        path = Path(directory)
        (path/"model.onnx").symlink_to(model)
        if tokenizer:
            (path/"tokenizer.json").symlink_to(tokenizer)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port = sock.getsockname()[1]
        env = dict(os.environ, CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1")
        proc = subprocess.Popen([sys.executable,str(SERVER),"--role",role,"--model",str(path/"model.onnx"),
                                 "--port",str(port),"--threads","1"],env=env,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        base = f"http://127.0.0.1:{port}"
        try:
            until = time.monotonic()+15
            while time.monotonic()<until:
                if proc.poll() is not None:
                    raise RuntimeError(proc.stderr.read().decode()[:500])
                try:
                    code, health, _ = request(base,"/health")
                    if code==200:
                        break
                except (URLError,TimeoutError):
                    time.sleep(.05)
            else:
                raise TimeoutError("health deadline")
            yield base, health
        finally:
            proc.terminate()
            proc.communicate(timeout=10)

def record_model(name):
    path,tok,role=DATA[name]
    return {"path":str(path),"sha256":digest(path),"bytes":path.stat().st_size,
            "tokenizer_sha256":digest(tok) if tok else None,"role":role}

def probe_text(name):
    with serve(name) as (base, health):
        result={"resource":record_model(name),"health":health,"cases":[],"entry":str(SERVER)}
        for index,(q,pos,neg) in enumerate(RETRIEVAL):
            if name=="e5":
                code,obj,ms=request(base,"/embed",{"texts":["query: "+q,"passage: "+pos,"passage: "+neg]})
                vec=np.asarray(obj.get("vectors",[]))
                scores=[float(vec[0] @ vec[i]) for i in (1,2)] if code==200 else []
            else:
                code,obj,ms=request(base,"/score",{"pairs":[[q,pos],[q,neg]]})
                scores=[float(v[0]) for v in obj.get("scores",[])]
            result["cases"].append({"id":index,"query":q,"positive":pos,"negative":neg,"code":code,
                                    "scores":scores,"correct":len(scores)==2 and scores[0]>scores[1],"ms":ms})
        result["correct"]=sum(x["correct"] for x in result["cases"])
        return result

def probe_nli():
    with serve("nli") as (base,health):
        code,obj,ms=request(base,"/score",{"pairs":[[prem,hyp] for _,prem,hyp,_ in NLI]})
        scores=obj.get("scores",[])
        cases=[{"id":key,"premise":prem,"hypothesis":hyp,"expected_label":target,
                "logits":logits,"predicted_label":int(np.argmax(logits)),
                "correct":int(np.argmax(logits))==target}
               for (key,prem,hyp,target),logits in zip(NLI,scores)]
        return {"resource":record_model("nli"),"health":health,"id2label":{"0":"not_entailment","1":"entailment"},
                "http_code":code,"batch_ms":ms,"cases":cases,"correct":sum(x["correct"] for x in cases),
                "scope":"Two-label Russian entailment model. Spanish and cross-language cases are stress probes."}

def probe_sentiment():
    texts=[("Я очень рад, всё прекрасно!","positive"),
           ("Я ужасно расстроен, это кошмар.","negative"),
           ("Файл находится в каталоге проекта.","neutral"),
           ("Сегодня хороший день.","positive"),
           ("Estoy muy feliz, todo va bien.","positive"),
           ("Esto es horrible, estoy muy triste.","negative")]
    with serve("sentiment") as (base,health):
        code,obj,ms=request(base,"/score",{"pairs":[[t,""] for t,_ in texts]})
        labels=["negative","neutral","positive"]
        cases=[{"text":t,"expected":expected,"logits":s,"predicted":labels[int(np.argmax(s))],
                "correct":labels[int(np.argmax(s))]==expected}
               for (t,expected),s in zip(texts,obj.get("scores",[]))]
        return {"resource":record_model("sentiment"),"health":health,"http_code":code,"batch_ms":ms,
                "cases":cases,"correct":sum(x["correct"] for x in cases),
                "scope":"Russian text-tone checkpoint. Spanish is a negative coverage probe; scores alone do not identify owner mood."}

def probe_vad():
    so=ort.SessionOptions()
    so.intra_op_num_threads=so.inter_op_num_threads=1
    sess=ort.InferenceSession(str(DATA["vad"][0]),so,providers=["CPUExecutionProvider"])
    feeds={"input":np.zeros((1,576),np.float32),"state":np.zeros((2,1,128),np.float32),
           "sr":np.asarray(16000,np.int64)}
    start=time.perf_counter()
    out=sess.run(None,feeds)
    direct={"probability":float(out[0].reshape(-1)[0]),"ms":round((time.perf_counter()-start)*1000,3)}
    with serve("vad") as (base,health):
        code,obj,ms=request(base,"/infer",{"inputs":{k:v.tolist() for k,v in feeds.items()}})
    return {"resource":record_model("vad"),"inputs":[{"name":x.name,"type":x.type,"shape":x.shape} for x in sess.get_inputs()],
            "native_silence":direct,"health":health,"http_code":code,"http_response":obj,
            "http_ms":ms,"scope":"Native silence invocation versus same tensors through exact HTTP input path."}

def main():
    report={"expected_snapshot":"e4c59c948cceedc5abad94d82fe877d3daf7f22b","server_sha256":digest(SERVER),
            "provider":"CPUExecutionProvider","threads":1,"inference":{"local":True,"k1":False},"models":{}}
    for name in DATA:
        try:
            value=probe_text(name) if name in {"e5","rerank"} else {"nli":probe_nli,"sentiment":probe_sentiment,"vad":probe_vad}[name]()
            report["models"][name]=value
            print(name,value.get("correct"),value.get("http_code"),value.get("http_response"),flush=True)
        except Exception as exc:
            report["models"][name]={"error":type(exc).__name__+": "+str(exc)}
            print(name,report["models"][name],flush=True)
        output_path("native_probe_results.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
if __name__=="__main__":
    main()
