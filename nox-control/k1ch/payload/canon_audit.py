import json, pathlib, subprocess, time, glob, os
R=pathlib.Path('/workspace/nox')
def rj(p,d=None):
    try: return json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
    except Exception: return d
def sh(c,t=15):
    try: return subprocess.run(c,shell=True,capture_output=True,text=True,timeout=t).stdout.strip()
    except Exception as e: return 'ERR '+repr(e)[:60]
o={'ts':int(time.time())}
st=sh('supervisorctl status').splitlines()
o['sup_total']=len(st); o['sup_running']=sum('RUNNING' in l for l in st); o['sup_not_running']=[l[:70] for l in st if 'RUNNING' not in l][:25]
hb=[rj(f,{}) for f in glob.glob(str(R/'state/selfheal/hb_*.json'))]
o['hb_n']=len(hb); o['hb_ok']=sum(1 for h in hb if h.get('health')=='OK' or h.get('status')=='OK')
o['svc_hb_bad']=[ (h.get('svc') or h.get('name'),h.get('reason_code') or h.get('reason')) for h in hb if (h.get('health') or h.get('status')) not in ('OK','NOT_IMPLEMENTED',None)][:15]
# EL-03
reg=R/'features/REGISTRY.json'; txt=reg.read_text(errors='ignore') if reg.exists() else ''
o['el03']={'registry':reg.exists(),'hpcc':'@hpcc-js/wasm' in txt,'vad':'@ricky0123/vad-web' in txt,'bytes':len(txt)}
# EL-04
o['el04']={'canary_snapshot':sh('ls -t /workspace/nox/state/omni 2>/dev/null | grep -i -E "canary|seed|snapshot" | head -3'),'omni_dir':sh('ls /workspace/nox/state/omni 2>/dev/null | head -20')}
# EL-05..08
for k,p in {'omni_v3_receipt':'state/omni/omni_v3_receipt.json','governor_live':'state/omni/governor_live.json','swarm_10k':'state/omni/swarm_10k_status.json'}.items():
    d=rj(R/p); o[k]=(json.dumps(d,ensure_ascii=False)[:500] if d is not None else 'MISSING')
ta=rj(R/'state/task_admin/registry.json')
if isinstance(ta,dict):
    items=ta.get('tasks') or ta.get('items') or ta
    try:
        vals=list(items.values()) if isinstance(items,dict) else items
        c={}
        for v in vals: s=(v.get('status') if isinstance(v,dict) else None) or '?'; c[s]=c.get(s,0)+1
        o['taskadmin_status']=dict(sorted(c.items(),key=lambda x:-x[1])[:8])
    except Exception as e: o['taskadmin_status']='ERR '+repr(e)[:50]
else: o['taskadmin_status']='MISSING'
# promoter / V15 facts
o['promoter']=rj(R/'state/swarm/promoter_status.json')
o['promoter_proc']=sh("ps -eo pid,etime,args | grep -i promot | grep -v grep | head -3 | cut -c1-160")
o['owner_dec_n']=len((rj(R/'state/unhold/owner_decisions.json',{}) or {}).get('items',{}) or {})
oq=R/'state/unhold/OWNER_QUEUE.md'; o['owner_queue_head']=oq.read_text(errors='ignore').splitlines()[:12] if oq.exists() else 'MISSING'
o['gem_ledger_ids']=list(((rj(R/'state/channels/gem_bridge_ledger.json',{}) or {}).get('done',{}) or {}).keys())[-12:]
o['caddy_bak']=sh('ls -t /workspace/nox/ops/web_chat_auth | grep -i bak | head -5')
o['recent_state_changes']=sh("find /workspace/nox/state -maxdepth 2 -type f -mmin -90 2>/dev/null | head -25")
# EL-12/13/15/17
o['el12_life_log']=sh("tail -c 600 /workspace/nox/state/life/nox_life.log 2>/dev/null || ls /workspace/nox/state | head -3")
o['el13']={'soul':sh('ls /workspace/nox/soul_memfs 2>/dev/null | head -8'),'sleep':sh('ls -t /workspace/nox/state/mind 2>/dev/null | grep -i sleep | head -3')}
o['el15']=sh('ls /workspace/nox/tools/mcp_quarantine 2>/dev/null | head -5') or 'EMPTY/MISSING'
o['el17']={'lexicon':sh('ls -la /workspace/nox/features/lexicon* /workspace/nox/state/lexicon* 2>/dev/null | head -4'),'v7_lexicon_port':sh("curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8500/v7/lexicon || true")}
o['cal']=rj(R/'state/mind/calibration_metrics.json')
w=R/'state/mind/canon_audit_sv.json'; w.write_text(json.dumps(o,ensure_ascii=False,indent=1),encoding='utf-8')
print(json.dumps(o,ensure_ascii=False)[:9000])
