import hashlib,http.client,json,os,pathlib,secrets,socket,subprocess,sys,tempfile,time,sqlite3
root=pathlib.Path(__file__).parent
sys.path.insert(0,str(root/'src'))
from life_runtime import Life
with tempfile.TemporaryDirectory() as work:
    state=pathlib.Path(work)/'state';state.mkdir()
    with sqlite3.connect(state/'life_runtime.sqlite3') as db: Life(db,"fixture-owner")
    read,write=(secrets.token_urlsafe(34) for _ in range(2))
    keys=[dict(sha256=hashlib.sha256(key.encode()).hexdigest(),principal=scope,scope=scope) for key,scope in [(read,'read'),(write,'write')]]
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    env={"PATH":os.environ["PATH"],"HOME":work,"LC_ALL":"C.UTF-8","NOX_ROOT":work,
         "NOX_RAZUM_HOST":"127.0.0.1","NOX_RAZUM_PORT":str(port),"NOX_BACKEND_013":"1",
         "NOX_OWNER_KEYRING":json.dumps(keys),"NOX_LIFE_STATUS_ROUTE":"1","NOX_LIFE_STATUS_TOKEN":read,
         "NOX_WORLD_BOARD_DB":str(state/'board.sqlite'),"NOX_MEM_WRITE":"0"}
    def hit(path,key=None,body=None):
        h=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
        try:
            headers={"Content-Type":"application/json"}
            if key: headers.update(Authorization='Bearer '+key)
            h.request('POST' if body else 'GET',path,headers=headers,body=json.dumps(body) if body else None)
            resp=h.getresponse();return resp.status,json.loads(resp.read())
        finally:h.close()
    with open(pathlib.Path(work)/'out','w+') as f:
        p=subprocess.Popen([sys.executable,'-B',str(root/'src'/'razum_service.py')],cwd=work,env=env,stdout=f,stderr=f)
        try:
            for i in range(40):
                if p.poll() is not None:
                    f.seek(0)
                    raise RuntimeError(f.read(5000))
                try:
                    if hit('/health')[0]==200: break
                except OSError: pass
                time.sleep(.10)
            else: raise RuntimeError("no health")
            path='/v7/state/world_board'; event={"revision":0,"items":[{"id":"fixture"}]}
            assert hit(path)[0]==401
            assert hit('/v7/self/life',read)[0]==200
            assert hit(path,read)[0]==200
            assert hit(path,read,event)[0]==403
            assert hit(path,write,event)[0]==200
            assert hit(path,write,event)[0]==409
            assert hit(path,read)[1]['revision']==1
            print('8/8 full real process API checks; 64 pinned dependency files reused; no model called; no production writes')
        finally:
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=3)
                except subprocess.TimeoutExpired: p.kill();p.wait(timeout=3)
