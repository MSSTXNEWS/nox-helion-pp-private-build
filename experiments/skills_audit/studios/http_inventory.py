"""Exercise each registered studio HTTP route on an isolated local server."""
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'snapshot/deploy/studii'))
with tempfile.TemporaryDirectory(prefix="nox-http-studio-") as temp:
    os.environ["NOX_ROOT"]=temp
    for role in ["BODY","OPUS","COMFY","WHISPER"]:
        os.environ["NOX_PORT_"+role]="1"
    os.environ["NOX_VOICE_DEVICE"]="cpu"
    import studii_service as service
    server=service.serve("127.0.0.1",0)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    base="http://127.0.0.1:"+str(server.server_address[1])
    pcm=base64.b64encode(b"\0"*32000).decode()
    inputs={
        "/voice/stt":dict(pcm_b64=pcm,lang="ru"),
        "/voice/tts":dict(text="Проверка локального голоса.",lang="ru"),
        "/voice/vad":dict(pcm_b64=pcm),
        "/voice/respond":dict(pcm_b64=pcm),
        "/studio/photo":dict(prompt="Геометрическая фигура",w=320,h=240),
        "/studio/video":dict(prompt="Геометрическая фигура"),
        "/studio/write":dict(brief="Описание фигуры",words=20,rounds=1),
        "/legal/search":dict(q="fixture",jur="ru"),
        "/legal/case":dict(facts="synthetic fixture"),
        "/legal/oar":dict(facts="synthetic fixture",lang="ru"),
        "/legal/guard":dict(text="synthetic fixture",jur="ru"),
        "/sensorium":dict(text="Результат сохранён."),
        "/persona":{},
        "/persona/initiative":dict(open_tasks=[]),
        "/media/submit":dict(request_id="audit",project="test",profile="flux_q4_0",prompt="Геометрическая фигура")}
    rows=[]
    try:
        queries=[("GET",p,None) for p in service.ROUTES_GET]+[("POST",p,inputs[p]) for p in service.ROUTES_POST]
        for method,path,body in queries:
            data=None if body is None else json.dumps(body).encode()
            request=urllib.request.Request(base+path,data=data,headers={"Content-Type":"application/json"},method=method)
            began=time.perf_counter()
            try:
                with urllib.request.urlopen(request,timeout=10) as response:
                    code=response.status
                    payload=json.load(response)
            except urllib.error.HTTPError as error:
                code=error.code
                payload=json.load(error)
            except Exception as error:
                code=None
                payload={"error":type(error).__name__+": "+str(error)}
            rows.append(dict(method=method,path=path,http_code=code,seconds=round(time.perf_counter()-began,6),
                             response=payload,transport_pass=code==200,
                             live_model_success=False,scope="native service, empty isolated state, backends unavailable"))
    finally:
        server.shutdown()
        thread.join(timeout=3)
        server.server_close()
    result=dict(snapshot="e4c59c948cceedc5abad94d82fe877d3daf7f22b",routes=len(rows),
                transport_pass=sum(r["transport_pass"] for r in rows),rows=rows)
    (here/'http_inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"}))
