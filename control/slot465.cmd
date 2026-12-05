set -eu
umask 077
nice -n 10 python3 -I -B - <<'PY'
import datetime, json, os, shutil, stat, tempfile, time
from pathlib import Path
R=Path('/workspace/nox')
REPORT=R/'control_reports/NOX-K1-rebuildable-cache.txt'
MIN_AGE=7*86400
def open_inodes():
    live=set()
    for pid in Path('/proc').iterdir():
        if not pid.name.isdigit():continue
        try:
            for fd in (pid/'fd').iterdir():
                try: s=fd.stat();live.add((s.st_dev,s.st_ino))
                except FileNotFoundError:pass
            with (pid/'maps').open(errors='replace') as m:
                for line in m:
                    a=line.split(maxsplit=5)
                    if len(a)>4 and a[4].isdigit() and int(a[4]):
                        x,y=(int(s,16) for s in a[3].split(':'));live.add((os.makedev(x,y),int(a[4])))
        except (FileNotFoundError,ProcessLookupError):continue
        except PermissionError:
            try: status=(pid/'stat').read_text().rsplit(')',1)[1].split()[0]
            except FileNotFoundError:continue
            if status not in ('Z','X'):raise
    return live
def select(device):
    scopes=[(R/'.cache/pip/http-v2',lambda p:p.name.endswith('.body')),
            (R/'.cache/pip/wheels',lambda p:p.suffix=='.whl'),
            (Path('/root/.cache/pip/http-v2'),lambda p:p.name.endswith('.body')),
            (Path('/root/.cache/pip/wheels'),lambda p:p.suffix=='.whl'),
            (Path('/root/.npm/_cacache/content-v2'),lambda p:True),
            (Path('/var/cache/apt/archives'),lambda p:p.suffix=='.deb' and p.parent==Path('/var/cache/apt/archives'))]
    found={}
    for base,okay in scopes:
        if base.resolve()!=base or not base.is_dir() or base.stat().st_dev!=device:continue
        for d,_,fs in os.walk(base,followlinks=False):
            for f in fs:
                p=Path(d)/f
                if not okay(p) or p.resolve()!=p:continue
                try:s=p.lstat()
                except FileNotFoundError:continue
                if stat.S_ISREG(s.st_mode) and s.st_dev==device and s.st_nlink==1 and time.time()-max(s.st_mtime,s.st_ctime)>MIN_AGE and s.st_blocks>0:
                    found[p]=s
    return sorted(found.items(),key=lambda z:z[1].st_blocks,reverse=True)
def main():
    before=shutil.disk_usage(R).free
    d={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'finished','files_deleted':0,
       'allocated_bytes_removed':0,'weight_files_touched':False,'free_before_bytes':before}
    try:
        if REPORT.parent.resolve()!=REPORT.parent or not REPORT.parent.is_dir():raise ValueError('unsafe report')
        dev=R.stat().st_dev; living=open_inodes()
        for p,s in select(dev)[:50000]:
            try:
                cur=p.lstat()
                k=(s.st_dev,s.st_ino)
                if cur!=s or k in living:continue
                p.unlink();d['files_deleted']+=1;d['allocated_bytes_removed']+=s.st_blocks*512
            except OSError:continue
    except (OSError,ValueError) as e:
        d.update(status='hold',reason=type(e).__name__)
    d['free_after_bytes']=shutil.disk_usage(R).free;d['free_delta_bytes']=d['free_after_bytes']-before
    if REPORT.parent.resolve()==REPORT.parent and REPORT.parent.is_dir():
        with tempfile.NamedTemporaryFile('w',dir=REPORT.parent,delete=False) as t:
            path=Path(t.name);json.dump(d,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
        os.replace(path,REPORT)
    print(json.dumps(d,sort_keys=True))
if __name__=='__main__':main()
PY
