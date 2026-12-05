set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
py=$(command -v python3)
case "$py" in /*) ;; *) exit 78;; esac
t=$(mktemp /tmp/nox-dl489.XXXXXXXX)
trap 'rm -f -- "$t"' EXIT
cat > "$t" <<'PY'
import concurrent.futures as cf, datetime as dt, fcntl, fnmatch, hashlib, json, os, re, shutil, subprocess as sp, tempfile, time, urllib.parse as u, urllib.request as q
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; H=Path('/dev/shm'); B=H/'nox-verified-stage'
ALLOW=set('body-mtp hy-mt1.5-7b math-prm opus-35b prompt-guard skywork-vl-reward devstral-small-2-24b glm-47 shieldgemma-2b lynx-8b nemotron-code-7b qwen25-coder-7b qwq-32b mt-ru-en qwen3-32b ace-step-1.5 flux2-klein-4b mistral-small-24b mt-en-ru tabicl-v2-clf gpt-oss-20b gemma3-12b chatterbox-mtl tlite-2.1 nemotron-nano-4b'.split())
COMPANION=set('body-mtp skywork-vl-reward lynx-8b ace-step-1.5 flux2-klein-4b chatterbox-mtl'.split())
FNAME=re.compile(r'[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*')
REPO=re.compile(r'[A-Za-z0-9._-]+/[A-Za-z0-9._-]+')
HEX=re.compile(r'[a-f0-9]{64}'); REV=re.compile(r'[a-f0-9]{40}')
LIMIT=100; G=1<<30; RESERVE=12*G
class Hold(Exception):pass
class TLS(q.HTTPRedirectHandler):
    def redirect_request(self,r,*a,**k):
        target=a[-1]
        if u.urlsplit(target).scheme!='https':raise Hold('unsafe_redirect')
        return super().redirect_request(r,*a,**k)
op=q.build_opener(q.ProxyHandler({}),TLS())
def txn(path,x):
    if path.parent.resolve()!=path.parent:raise Hold('unsafe_report_path')
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as t:
        temp=Path(t.name);json.dump(x,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
    try:os.replace(temp,path)
    finally:temp.unlink(missing_ok=True)
def load(p):
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise Hold('inventory_invalid')
    return json.loads(p.read_bytes())
def budget():
    if len(Path('/proc/swaps').read_text().splitlines())!=1:raise Hold('swap_enabled')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    free=int(line.split()[1])*1024
    rel=next((x[3:] for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::')),None)
    base=Path('/sys/fs/cgroup')
    if not rel or not rel.startswith('/') or '..' in Path(rel).parts or not (base/'cgroup.controllers').is_file():raise Hold('cgroup_budget_unknown')
    group=base/rel.lstrip('/')
    if not group.is_dir() or not (group/'memory.current').is_file():raise Hold('cgroup_path_unknown')
    for g in (group,*group.parents):
        if g!=base and base not in g.parents:break
        cap=g/'memory.max'
        if cap.is_file():
            s=cap.read_text().strip()
            if s!='max':free=min(free,int(s)-int((g/'memory.current').read_text()))
        if g==base:break
    return max(0,min(free,shutil.disk_usage(H).free)-RESERVE)
def public_contract(e):
    repo=e.get('repo'); include=e.get('include')
    if not isinstance(repo,str) or not REPO.fullmatch(repo) or any(t in ('.','..') for t in repo.split('/')) or not isinstance(include,str) or not include.strip():raise Hold('exact_catalog_pattern_missing')
    masks=[x.strip() for x in include.split(',') if x.strip()]
    uri='https://huggingface.co/api/models/'+u.quote(repo,safe='/')+'?blobs=true'
    with op.open(uri,timeout=12) as res:
        raw=res.read(4194305)
    if len(raw)>4194304:raise Hold('metadata_too_large')
    d=json.loads(raw); rev=d.get('sha')
    pinned=e.get('revision')
    if not isinstance(rev,str) or not REV.fullmatch(rev) or (pinned and pinned!=rev):raise Hold('source_revision_unverified_or_drifted')
    if d.get('gated') or d.get('private'):raise Hold('gated_source')
    matches=[]
    for f in d.get('siblings',[]):
        path=f.get('rfilename')
        if not isinstance(path,str) or not path.lower().endswith('.gguf') or not any(fnmatch.fnmatchcase(path,k) or fnmatch.fnmatchcase(path.rsplit('/',1)[-1],k) for k in masks):continue
        matches.append((path,f.get('lfs') or {},f.get('size')))
    if len(matches)!=1:raise Hold('ambiguous_or_multifile_package')
    path,lfs,size=matches[0]
    h=lfs.get('sha256'); n=lfs.get('size',size)
    if not FNAME.fullmatch(path) or any(t in ('.','..') for t in path.split('/')) or re.search(r'-\d+-of-\d+\.gguf$',path,re.I) or re.search(r'mmproj|projector|mtp',path,re.I):raise Hold('package_dependencies_unverified')
    if not isinstance(h,str) or not HEX.fullmatch(h) or type(n) is not int or n<1024 or (size is not None and size!=n):raise Hold('authoritative_hash_or_size_missing')
    return (e['name'],repo,rev,path,h,n)
def dl(c):
    name,repo,rev,path,digest,n=c
    dest=B/(name+'-'+rev[:12]); started=time.monotonic()
    if dest.exists() or dest.is_symlink():return dict(alias=name,status='hold_existing_stage')
    with tempfile.TemporaryDirectory(prefix='.part-',dir=B) as t:
        d=Path(t); f=d/Path(path).name; h=hashlib.sha256(); got=0
        url='https://huggingface.co/'+u.quote(repo,safe='/')+'/resolve/'+rev+'/'+u.quote(path,safe='/')
        with op.open(url,timeout=30) as z, f.open('xb') as fd:
            while block:=z.read(2*1024*1024):
                if time.monotonic()-started>5400 or got+len(block)>n:raise Hold('download_bound')
                if got==0 and not block.startswith(b'GGUF'):raise Hold('not_a_gguf')
                h.update(block);fd.write(block);got+=len(block)
            fd.flush();os.fsync(fd.fileno())
        if got!=n or h.hexdigest()!=digest:raise Hold('bytes_or_sha256_mismatch')
        txn(d/'proof.json',dict(alias=name,repo=repo,revision=rev,source_file=path,sha256=digest,bytes=n,status='verified_weight_only_not_activated'))
        os.rename(d,dest)
    return dict(alias=name,status='verified_weight_only',bytes=n,seconds=round(time.monotonic()-started,1))
def wrap(c):
    try:return dl(c)
    except Hold as x:return dict(alias=c[0],status='hold',reason=str(x))
    except (OSError,ValueError):return dict(alias=c[0],status='hold',reason='transfer_or_metadata_unavailable')
def report(d):
    d['checked_at']=dt.datetime.now(dt.timezone.utc).isoformat(); d['disk_free_bytes']=shutil.disk_usage(R).free
    txn(P/'NOX-K1-download-489.json',d)
def publish(d):
    # Existing authenticated private channel only; no secrets or public reports.
    if not shutil.which('glab'):return
    pid='88215743'; branch='nox-private-telemetry'
    def api(path,*a,data=None):
        p=sp.run(['glab','api','--hostname','gitlab.com',path,*a],input=json.dumps(data) if data is not None else None,text=True,capture_output=True,timeout=8)
        return json.loads(p.stdout) if p.returncode==0 and len(p.stdout)<1048576 else None
    try:
        project=api('projects/'+pid)
        if not isinstance(project,dict) or str(project.get('id'))!=pid or project.get('visibility')!='private' or not isinstance(project.get('default_branch'),str):return
        path='projects/'+pid+'/repository/'
        old=api(path+'branches/'+branch)
        file=api(path+'files/nox-download-489.json?ref='+branch) if old else None
        payload=dict(branch=branch,commit_message='[skip ci] NOX bounded download receipt',actions=[dict(action='update' if file else 'create',file_path='nox-download-489.json',content=json.dumps(d,sort_keys=True)+'\n')])
        if not old:payload['start_branch']=project['default_branch']
        api(path+'commits','-X','POST','--input','-',data=payload)
    except (OSError,ValueError,TypeError,sp.TimeoutExpired):return
def main():
    q=sp.run(['findmnt','-n','-o','FSTYPE','-T',str(H)],capture_output=True,text=True,timeout=4)
    if q.returncode or q.stdout.strip()!='tmpfs' or H.resolve()!=H:raise Hold('verified_tmpfs_required')
    B.mkdir(mode=0o700,exist_ok=True)
    if B.resolve()!=B or not B.is_dir() or B.stat().st_uid!=os.geteuid() or B.stat().st_mode&0o077:raise Hold('unsafe_stage')
    b=budget(); rows=[]; choices=[]
    inv=load(P/'NOX-K1-missing-models-487.json')
    age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(inv['checked_at'].replace('Z','+00:00'))).total_seconds()
    if not 0<=age<=7200:raise Hold('inventory_expired')
    absent={x['alias'] for x in inv['items']} & ALLOW
    repo=R/'control_repo/deploy'
    excluded={e['name'] for e in load(repo/'nox_v4/exclusion_policy.json')['retired_by_owner']}
    cat={e['name']:e for e in load(repo/'model_map.json')}
    available=b
    for name in sorted(absent,key=lambda n:(cat.get(n,{}).get('priority',999),n)):
        if name in excluded or name not in cat or name in COMPANION:
            rows.append(dict(alias=name,status='hold',reason='excluded_or_full_bundle_manifest_required'));continue
        try:c=public_contract(cat[name])
        except Hold as e:rows.append(dict(alias=name,status='hold',reason=str(e)));continue
        except (OSError,ValueError,TypeError,AttributeError):rows.append(dict(alias=name,status='hold',reason='upstream_metadata_unavailable'));continue
        if c[-1]>available:rows.append(dict(alias=name,status='hold',reason='insufficient_ram_budget'));continue
        choices.append(c); available-=c[-1]
    if choices and sum(c[-1] for c in choices)>budget():raise Hold('ram_pressure_after_inventory')
    workers=min(LIMIT,len(choices))
    d=dict(status='downloading' if workers else 'hold',max_workers=LIMIT,selected_workers=workers,selected_bytes=sum(c[-1] for c in choices),rows=rows,changed_runtime=False,persistent_weight_writes=False)
    report(d)
    if workers:
        # Send only the completed report outside the server.
        with cf.ThreadPoolExecutor(max_workers=workers) as pool:
            jobs=[pool.submit(wrap,c) for c in choices]
            for f in cf.as_completed(jobs):
                rows.append(f.result()); report(d)
        d['status']='finished'
    return d
if __name__=='__main__':
    # One operator request, one worker; a duplicate dispatch never overwrites the active receipt.
    with os.fdopen(os.open(P/'.nox-download-489.lock',os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600),'w') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit(75)
        try:d=main()
        except Hold as e:d=dict(status='hold',reason=str(e),selected_workers=0)
        except (OSError,ValueError,KeyError,AttributeError,TypeError,StopIteration,sp.TimeoutExpired):d=dict(status='hold',reason='preflight_incomplete',selected_workers=0)
        report(d);publish(d);print(json.dumps(d,sort_keys=True))
PY
"$py" -I -B -c 'import sys; compile(open(sys.argv[1],"rb").read(),sys.argv[1],"exec")' "$t"
# The worker owns this private temp file and deletes it on exit.
nohup sh -c 'timeout 5500 "$1" -I -B "$2"; z=$?; rm -f -- "$2"; exit "$z"' sh "$py" "$t" </dev/null >/dev/null 2>&1 &
trap - EXIT
printf 'NOX_DOWNLOAD_DISPATCHED pid=%s report=NOX-K1-download-489.json\n' "$!"
