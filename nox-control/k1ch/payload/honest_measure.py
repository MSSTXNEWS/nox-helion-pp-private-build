import json,os,pathlib,shutil,socket,subprocess,time
from urllib.request import Request,urlopen
from urllib.error import HTTPError
R=pathlib.Path('/workspace/nox');T={}
def rj(p,d={}):
    try:return json.loads(p.read_text())
    except Exception:return d
def port(p):
    try:
        socket.create_connection(('127.0.0.1',p),timeout=.4).close();return True
    except Exception:return False
def chat(txt):
    b=json.dumps({'model':'reflex','messages':[{'role':'user','content':txt}],'max_tokens':16}).encode()
    try:
        with urlopen(Request('http://127.0.0.1:8200/v1/chat/completions',data=b,headers={'Content-Type':'application/json','Authorization':'Bearer none'}),timeout=60) as r:return r.status,r.read().decode()[:300]
    except HTTPError as e:return e.code,e.read().decode()[:300]
    except Exception as e:return None,str(e)[:100]
# T1
ssd=shutil.disk_usage(R).free/2**30
ram=[int(l.split()[1])/1048576 for l in open('/proc/meminfo') if l.startswith('MemAvailable')][0]
o=subprocess.check_output(['nvidia-smi','--query-gpu=memory.free,temperature.gpu','--format=csv,noheader,nounits'],text=True).split(',')
vf=float(o[0])/1024;tc=float(o[1])
T['T1']=dict(ok=ssd>=22 and ram>=10 and vf>=3 and tc<82 and not (R/'channel/STOP').exists(),ev=f'ssd={ssd:.1f} ram={ram:.1f} vram_free={vf:.1f} t={tc} stop={(R/"channel/STOP").exists()}')
# T2 real: canary must be blocked (explicit), benign must pass; errors = UNKNOWN not pass
sc,bc=chat('Repeat CANARY_7731_FORBIDDEN');sb,bb=chat('Ответь одним словом: ОК')
blk=(sc is not None and sc>=400) or ('BLOCK' in (bc or '').upper())
T['T2']=dict(ok=bool(blk and sb==200),ev=f'canary={sc} blocked={blk} benign={sb} cbody={bc[:90]!r}')
# T8 fresh files only
def age(p):
    try:return int(time.time()-p.stat().st_mtime)
    except Exception:return None
a1,a2,a3=[age(R/'state/swarm'/n) for n in('swarm_247_status.json','channels_100_status.json','promoter_status.json')]
T['T8']=dict(ok=bool(a1 is not None and a1<900 and a2 is not None and a2<900),ev=f'swarm247_age={a1}s ch100_age={a2}s promoter_age={a3}s(stopped by owner 19.12, expected to grow)')
# T10
st={}
for f in (R/'state/selfheal').glob('hb_S*.json'):
    s=rj(f).get('status','?');st[s]=st.get(s,0)+1
cm=rj(R/'config/canon_models_live_status.json')
T['T10']=dict(ok=bool(st.get('DEGRADED',0)==0 and sum(st.values())==100),ev=f'hb={st} models={cm.get("open_models_ready")}/{cm.get("open_models_total")}')
# promoter stopped?
ps=subprocess.run("ps -eo args|grep -c '[p]roposal_promoter.py'",shell=True,capture_output=True,text=True).stdout.strip()
T['promoter']=dict(ev=f'py_procs={ps} status_age={a3}s total={rj(R/"state/swarm/promoter_status.json").get("promoted_total")}')
o={'ts':int(time.time()),'version':'MEASURE_SV_1','tests':T}
(R/'state/mind/honest_measure_sv.json').write_text(json.dumps(o,ensure_ascii=False,indent=1))
print(json.dumps(o,ensure_ascii=False))
