set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
nice -n 10 python3 -I -B - <<'PY'
import datetime as dt, hashlib, json, os, re, shutil, stat, subprocess as sp, tempfile, time
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; H=Path('/dev/shm')
def run(a,**k):
    try:return sp.run(a,capture_output=True,timeout=8,**k)
    except (OSError,sp.SubprocessError):return None
def sample():
    # A bounded, recent sample from known existing NOX reports; bytes never leave the process.
    pieces=[]
    for f in ('express_up.txt','NOX-K1-workload-stop-484.txt','NOX-K1-bringup-487.json','NOX-K1-cascade-preflight-488.json','NOX-K1-download-489.json'):
        p=P/f
        try:
            if p.resolve()!=p or not stat.S_ISREG(p.lstat().st_mode):continue
            with p.open('rb') as src:pieces.append(src.read(128*1024))
        except OSError:continue
    return b'\n'.join(pieces)
def compression():
    z=shutil.which('zstd');data=sample()
    if not z or len(data)<1024:return dict(status='hold_tool_or_sample_missing')
    h=hashlib.sha256(data).digest();out=[]
    for lvl in (3,7,12,19):
        t=time.monotonic();c=run([z,'-q','-T1','-'+str(lvl),'-c'],input=data); ms=(time.monotonic()-t)*1000
        if not c or c.returncode or len(c.stdout)>=len(data):continue
        d=run([z,'-q','-d','-c'],input=c.stdout)
        if not d or d.returncode or hashlib.sha256(d.stdout).digest()!=h:continue
        out.append(dict(level=lvl,archive_bytes=len(c.stdout),ms=round(ms,2),saved_ratio=round(1-len(c.stdout)/len(data),4)))
    # Let max compression compete rather than assume it benefits concurrent work.
    pareto=[x for x in out if not any(y['archive_bytes']<=x['archive_bytes'] and y['ms']<=x['ms'] and (y['archive_bytes']<x['archive_bytes'] or y['ms']<x['ms']) for y in out)]
    return dict(status='verified_sample' if out else 'hold_no_reversible_gain',source_bytes=len(data),levels=out,pareto_levels=[x['level'] for x in pareto],installed=False)
def llama():
    out=[];flag=re.compile(r'[A-Za-z0-9_]{1,24}')
    for p in Path('/proc').iterdir():
        if not p.name.isdecimal():continue
        try:
            exe=Path(os.readlink(p/'exe'))
            if exe.name!='llama-server':continue
            argv=(p/'cmdline').read_bytes()[:32768].decode(errors='replace').split('\0')
            kv={}
            for n in ('-ctk','-ctv','--cache-type-k','--cache-type-v','--parallel','--ctx-size','--flash-attn'):
                try:v=argv[argv.index(n)+1]
                except (ValueError,IndexError):continue
                if flag.fullmatch(v):kv[n]=v
            out.append(kv)
            if len(out)==8:break
        except OSError:continue
    return dict(active_flags=out,state='observed' if out else 'not_observed',lower_precision_change=False,quality_test='NOT_RUN')
pv=run(['nvidia-smi','--query-gpu=memory.used,memory.free,utilization.gpu,temperature.gpu','--format=csv,noheader,nounits'])
gpu=[]
if pv and not pv.returncode:
    for l in pv.stdout.decode(errors='replace').splitlines()[:8]:
        v=[x.strip() for x in l.split(',')]
        if len(v)==4 and all(x.isdecimal() for x in v):gpu.append(list(map(int,v)))
m={}
try:
    for l in Path('/proc/meminfo').read_text().splitlines():
        if l.split(':',1)[0] in ('MemAvailable','Shmem','SwapTotal','SwapFree'):m[l.split(':',1)[0]]=int(l.split()[1])*1024
except (OSError,ValueError,IndexError):pass
d=dict(mode='non_destructive_compression_probe',checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),
       disk_free_bytes=shutil.disk_usage(R).free,tmpfs_free_bytes=shutil.disk_usage(H).free,
       disk_archive_candidate=compression(),ram=m,vram=gpu,llama_kv=llama(),
       runtime_changed=False,original_files_changed=False,production_speedup='NOT_MEASURED')
with tempfile.NamedTemporaryFile('w',dir=P,delete=False) as t:
    temp=Path(t.name);json.dump(d,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,P/'NOX-K1-compression-492.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(d,sort_keys=True))
PY
