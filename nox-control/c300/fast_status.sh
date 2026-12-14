#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_FAST_STATUS_PY'
"""Bounded fixed read-only K1 status; no arguments, environment or private file contents returned."""
import datetime, hashlib, json, math, os, re, socket, stat, subprocess, time, urllib.error, urllib.request
from pathlib import Path
START = time.monotonic()
END = START + 9.0
PORTS = {8104,8080,8091,18092,8888,8105,8110,8108,8796,8097,18220,18797,18798,18799,18801,18802,8082,18091}
DEPENDENCIES = ['/opt/nox-kombank-intake-v10e/scoped-megaprint-05/codec.py', '/opt/nox-kombank-intake-v10e/scoped-megaprint-05/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-megaprint-05/plan.json', '/opt/nox-kombank-intake-v10e/scoped-megaprint-05/planner.py', '/opt/nox-kombank-intake-v10e/scoped-megaprint-05/policy.json', '/opt/nox-kombank-intake-v10e/scoped-megaprint-05/registry.hex', '/opt/nox-kombank-intake-v10e/scoped-megaprint-05/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/scoped-web6-v1/activation.json', '/opt/nox-kombank-intake-v10e/scoped-web6-v1/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-web6-v1/plan.json', '/opt/nox-kombank-intake-v10e/scoped-web6-v1/policy.json', '/opt/nox-kombank-intake-v10e/scoped-web6-v1/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/scoped-proc24-v1/activation.json', '/opt/nox-kombank-intake-v10e/scoped-proc24-v1/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-proc24-v1/plan.json', '/opt/nox-kombank-intake-v10e/scoped-proc24-v1/policy.json', '/opt/nox-kombank-intake-v10e/scoped-proc24-v1/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/scoped-proc70-v1/activation.json', '/opt/nox-kombank-intake-v10e/scoped-proc70-v1/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-proc70-v1/plan.json', '/opt/nox-kombank-intake-v10e/scoped-proc70-v1/policy.json', '/opt/nox-kombank-intake-v10e/scoped-proc70-v1/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/scoped-plink24-v1/activation.json', '/opt/nox-kombank-intake-v10e/scoped-plink24-v1/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-plink24-v1/plan.json', '/opt/nox-kombank-intake-v10e/scoped-plink24-v1/policy.json', '/opt/nox-kombank-intake-v10e/scoped-plink24-v1/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/scoped-v86-v1/activation.json', '/opt/nox-kombank-intake-v10e/scoped-v86-v1/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-v86-v1/plan.json', '/opt/nox-kombank-intake-v10e/scoped-v86-v1/policy.json', '/opt/nox-kombank-intake-v10e/scoped-v86-v1/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/scoped-load22-v1/activation.json', '/opt/nox-kombank-intake-v10e/scoped-load22-v1/owner_acceptance.py', '/opt/nox-kombank-intake-v10e/scoped-load22-v1/plan.json', '/opt/nox-kombank-intake-v10e/scoped-load22-v1/policy.json', '/opt/nox-kombank-intake-v10e/scoped-load22-v1/scoped_acceptance_v1.py', '/opt/nox-kombank-intake-v10e/reviewer-ed25519.pem', '/var/lib/nox-review-v10e', '/var/lib/nox-review-v10e/ed25519.pem', '/var/lib/nox-kombank-v10e', '/var/lib/nox-kombank-v10e/accepted.sqlite3', '/var/lib/nox-kombank-v10e/accepted.sqlite3-wal', '/var/lib/nox-kombank-v10e/accepted.sqlite3-shm', '/var/lib/nox-kombank-v10e/accepted.sqlite3-journal']
SUPERVISOR = '/usr/local/bin/supervisorctl'
SAFE_ENV = {'PATH':'/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin','LANG':'C','LC_ALL':'C'}
def sha(raw): return hashlib.sha256(raw).hexdigest()
def left(cap): return max(0.01, min(cap, END-time.monotonic()))
def kind(mode):
    return 'regular' if stat.S_ISREG(mode) else 'directory' if stat.S_ISDIR(mode) else 'symlink' if stat.S_ISLNK(mode) else 'other'
def metadata(path):
    result={'path':path}
    try:
        value=os.lstat(path)
        result.update(status='OBSERVED',kind=kind(value.st_mode),uid=value.st_uid,gid=value.st_gid,
                      mode=format(stat.S_IMODE(value.st_mode),'04o'),size=value.st_size,device=value.st_dev,inode=value.st_ino)
        resolved=os.path.realpath(path);result['resolved_path']=resolved
        try:
            target=os.stat(path)
            result.update(resolved_status='OBSERVED',resolved_kind=kind(target.st_mode),resolved_size=target.st_size)
        except OSError as exc: result['resolved_status']=type(exc).__name__
    except FileNotFoundError: result['status']='ABSENT'
    except OSError as exc: result.update(status='UNAVAILABLE',error_type=type(exc).__name__)
    return result
def command(argv, cap=2):
    if time.monotonic()>=END:return {'status':'BUDGET_EXHAUSTED'},b''
    try:
        value=subprocess.run(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                             env=SAFE_ENV,timeout=left(cap))
        if len(value.stdout)>262144:return {'status':'OUTPUT_LIMIT'},b''
        return {'status':'OBSERVED','returncode':value.returncode},value.stdout
    except Exception as exc:return {'status':'UNAVAILABLE','error_type':type(exc).__name__},b''
def supervisor():
    result,raw=command([SUPERVISOR,'status'],2.0);result['programs']=[];unparsed=0
    for line in raw.decode('utf-8','replace').splitlines():
        match=re.fullmatch(r'([A-Za-z0-9_.:-]{1,128})\s+(RUNNING|STARTING|STOPPED|STOPPING|BACKOFF|EXITED|FATAL|UNKNOWN)(?:\s+.*)?',line)
        if not match:unparsed+=1;continue
        pid=re.search(r'\bpid\s+(\d+)\b',line)
        result['programs'].append({'name':match[1],'state':match[2],'pid':int(pid[1]) if pid else None})
    result['unparsed_line_count']=unparsed
    return result
def gpu():
    result,raw=command(['/usr/bin/nvidia-smi','--query-gpu=index,name,utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],2.0)
    result['devices']=[]
    for line in raw.decode('utf-8','replace').splitlines():
        fields=[part.strip() for part in line.split(',')]
        if len(fields)!=5 or not fields[0].isdigit() or not re.fullmatch(r'[A-Za-z0-9 ()_.+/-]{1,128}',fields[1]):continue
        numbers=[float(x) if re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',x) else None for x in fields[2:]]
        result['devices'].append({'index':int(fields[0]),'name':fields[1],'utilization_percent':numbers[0],
                                  'memory_used_mib':numbers[1],'memory_total_mib':numbers[2]})
    return result
def port_owners():
    rows=[];by_inode={};errors=0;complete=True;cutoff=min(END-1.6,time.monotonic()+2.5)
    for table in ('tcp','tcp6'):
        try:
            for line in Path('/proc/net',table).read_text().splitlines()[1:]:
                fields=line.split()
                if fields[3]!='0A':continue
                address,port=fields[1].split(':');port=int(port,16)
                if port not in PORTS:continue
                row={'port':port,'family':table,'local_address_hex':address,'socket_inode':fields[9],'owners':[]}
                rows.append(row);by_inode.setdefault(fields[9],[]).append(row)
        except OSError:errors+=1;complete=False
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():continue
        if time.monotonic()>=cutoff:complete=False;break
        try:
            owned=set()
            for fd in (entry/'fd').iterdir():
                if time.monotonic()>=cutoff:complete=False;break
                try:target=os.readlink(fd)
                except FileNotFoundError:continue
                match=re.fullmatch(r'socket:\[(\d+)\]',target)
                if match and match[1] in by_inode:owned.add(match[1])
            if not owned:continue
            words=(entry/'stat').read_text().rsplit(')',1)[1].split()
            raw=(entry/'cmdline').read_bytes()[:65536]
            owner={'pid':int(entry.name),'start_ticks':int(words[19]),'executable_path':os.readlink(entry/'exe'),
                   'cmdline_sha256':sha(raw),'entrypoint_metadata':[]}
            for value in raw.split(b'\0'):
                try:path=value.decode('utf-8','strict')
                except UnicodeDecodeError:continue
                if len(path)<=512 and path.startswith(('/workspace/nox/','/opt/','/usr/','/venv/')) and path.endswith(('.py','.sh')):
                    owner['entrypoint_metadata'].append(metadata(path))
            for inode in owned:
                for row in by_inode[inode]:row['owners'].append(owner)
        except (FileNotFoundError,ProcessLookupError):continue
        except OSError:errors+=1;complete=False
    return {'listeners':rows,'scan_complete':complete,'scan_errors':errors,'whitelist':sorted(PORTS)}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def health(port,path):
    result={'port':port,'path':path}
    if time.monotonic()>=END:return {**result,'status':'BUDGET_EXHAUSTED'}
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        try:response=opener.open(urllib.request.Request('http://127.0.0.1:%d%s'%(port,path),headers={'Accept':'application/json'}),timeout=left(0.7))
        except urllib.error.HTTPError as error:response=error
        with response:
            result['http_status']=response.code
            raw=response.read(65537)
        result['status']='OBSERVED'
        if len(raw)<=65536:
            try:body=json.loads(raw)
            except (ValueError,UnicodeDecodeError):body=None
            if isinstance(body,dict):
                states={'ok','healthy','ready','degraded','unhealthy','error','starting','stopped','running','hold','busy'}
                value=body.get('status')
                if isinstance(value,str) and value.lower() in states:result['health_status']=value.lower()
                for key in ('ok','healthy','ready'):
                    if type(body.get(key)) is bool:result[key]=body[key]
                for key in ('queue_depth','active_workers','worker_count','model_count','running_services','uptime_s','uptime_seconds'):
                    if type(body.get(key)) in (int,float) and math.isfinite(body[key]):result[key]=body[key]
                for key in ('errors','warnings'):
                    if isinstance(body.get(key),(list,dict)):result[key+'_count']=len(body[key])
    except Exception as exc:result.update(status='UNAVAILABLE',error_type=type(exc).__name__)
    return result
report={'schema':'nox.k1.fast_status.v1','observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'identity':{'hostname':socket.gethostname(),'uid':os.getuid(),'euid':os.geteuid(),
                    'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip()},
        'native_mutation_attempted':False,'workload_acceptance_verified':False}
report['dependency_metadata']=[metadata(path) for path in DEPENDENCIES]
report['supervisor']=supervisor();report['gpu']=gpu();report['ports']=port_owners()
report['health']=[health(8091,'/v7/health'),health(8104,'/health'),health(8082,'/health')]
report['elapsed_seconds']=round(time.monotonic()-START,3)
print('NOX_K1_FAST_STATUS '+json.dumps(report,sort_keys=True,ensure_ascii=True),flush=True)
NOX_FAST_STATUS_PY
