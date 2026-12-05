set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
python3 -I -B - <<'PY'
import datetime as dt, json, os, re, shutil, subprocess as sp, tempfile
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; project='88215743'; branch='nox-private-telemetry'
def read(name):
    p=P/name
    try:
        if p.resolve()!=p or not p.is_file():return {},'missing'
        if p.stat().st_size>1048576:return {},'too_large'
        x=json.loads(p.read_bytes())
        return (x,'present') if isinstance(x,dict) else ({},'invalid_shape')
    except (OSError,ValueError):return {},'unreadable'
def clean(name):
    x,_=read(name)
    if not x:return None
    status=x.get('status','unknown'); reason=x.get('reason')
    safe=lambda s:s if isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9_]{1,60}',s) else None
    rows=x.get('rows',x.get('data',[]))
    delta=x.get('freed_bytes_observed',x.get('freed_delta_bytes'))
    return dict(status=safe(status),reason=safe(reason),deleted=sum(isinstance(y,dict) and y.get('status')=='deleted' for y in rows) if isinstance(rows,list) else None,freed_bytes=delta if type(delta) is int else None)
now=dt.datetime.now(dt.timezone.utc)
x,status=read('NOX-PC-VAULT-RECEIPT.json')
hashes=x.get('sha256'); eligible=set()
if status=='present':
    try:
        age=(now-dt.datetime.fromisoformat(x['checked_at'].replace('Z','+00:00'))).total_seconds()
        if x.get('kind')!='backup_verified' or not isinstance(hashes,list) or not all(isinstance(h,str) and re.fullmatch(r'[0-9a-f]{64}',h) for h in hashes):status='invalid_receipt'
        elif not 0<=age<=86400:status='stale_or_future_receipt'
        else:eligible=set(hashes);status='verified_receipt'
    except (AttributeError,TypeError,KeyError,ValueError):status='invalid_receipt_timestamp'
m,ms=read('NOX-PC-WEIGHTS-440.json')
items=m.get('items') if m.get('slot')==440 else None
eligible_rows=sum(1 for y in items if isinstance(y,dict) and isinstance(y.get('sha256'),str) and y['sha256'] in eligible and y.get('tier') in ('warm','cold') and y.get('storage')=='disk') if isinstance(items,list) else None
d=dict(schema=1,checked_at=now.isoformat(),disk_free_bytes=shutil.disk_usage(R).free,pc_receipt_status=status,eligible_manifest_rows=eligible_rows,
    warm=clean('NOX-K1-warm-cleanup-477.json'),cold=clean('NOX-K1-cold-cleanup-479.json'),model_stop=clean('NOX-K1-model-stop-482.json'))
def api(path,*args,data=None):
    if not shutil.which('glab'):return None
    p=sp.run(['glab','api','--hostname','gitlab.com',path,*args],input=json.dumps(data) if data is not None else None,capture_output=True,timeout=10,text=True)
    return json.loads(p.stdout) if p.returncode==0 and p.stdout and len(p.stdout)<1048576 else None
try:
    meta=api('projects/'+project)
    if isinstance(meta,dict) and str(meta.get('id'))==project and meta.get('visibility')=='private' and isinstance(meta.get('default_branch'),str):
        path='projects/'+project+'/repository/'
        prior=api(path+'branches/'+branch)
        file=api(path+'files/nox-report.json?ref='+branch) if prior else None
        payload=dict(branch=branch,commit_message='[skip ci] NOX bounded cleanup status',actions=[dict(action='update' if file else 'create',file_path='nox-report.json',content=json.dumps(d,sort_keys=True)+'\n')])
        if not prior:payload['start_branch']=meta['default_branch']
        response=api(path+'commits','-X','POST','--input','-',data=payload)
        transport='sent' if isinstance(response,dict) and response.get('id') else 'private_gitlab_write_unconfirmed'
    else: transport='no_authenticated_private_gitlab_session'
except (OSError,ValueError,TypeError,sp.TimeoutExpired):transport='private_gitlab_unavailable'
d['private_transport']=transport
with tempfile.NamedTemporaryFile('w',dir=P,delete=False) as t:
    temp=Path(t.name);json.dump(d,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,P/'NOX-K1-blockers-485.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(d,sort_keys=True))
PY
