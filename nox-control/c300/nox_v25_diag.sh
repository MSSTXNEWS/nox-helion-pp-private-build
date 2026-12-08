#!/usr/bin/env bash
# NOX K1: strictly read-only trusted runner vs runtime topology check.
set -Eeuo pipefail
[[ "${GITHUB_ACTOR:-}" == MSSTXNEWS ]] || exit 75
[[ "${GITHUB_REPOSITORY:-}" == MSSTXNEWS/nox-helion-pp-private-build ]] || exit 75
python3 -I -B - <<'PY'
import datetime,hashlib,json,os,pathlib,shutil,stat,subprocess
root=pathlib.Path('/workspace/nox')
look=['/workspace/nox','/workspace/nox/control_repo','/workspace/nox/state',
      '/workspace/nox/control_reports','/workspace/nox/ops',
      '/etc/supervisor/conf.d','/var/run/supervisor.sock',
      '/run/supervisor.sock','/var/run/supervisord.sock']
r={'schema':'nox.v25.k1.readonly-topology',
   'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
   'euid':os.geteuid(),
   'cwd_k1_root':root.is_dir(),
   'paths':{k:{'exists':pathlib.Path(k).exists(),
                'is_dir':pathlib.Path(k).is_dir(),
                'is_socket':stat.S_ISSOCK(pathlib.Path(k).stat().st_mode) if pathlib.Path(k).exists() else False}
            for k in look}}
try:
    import socket
    r['host_id_short']=hashlib.sha256(socket.gethostname().encode()).hexdigest()[:12]
except Exception:pass
try:
    p=subprocess.run(['supervisorctl','status'],capture_output=True,timeout=10)
    err=p.stderr.decode(errors='replace').lower()
    r['supervisorctl']={'available':True,'rc':p.returncode,
         'known_error':('no_supervisor_socket' if 'no such file' in err else
                        'connection_refused' if 'refused' in err else
                        'other_nonzero' if p.returncode else 'none'),
         'stdout_lines':len(p.stdout.splitlines())}
except (OSError,subprocess.TimeoutExpired):
    r['supervisorctl']={'available':False}
try:
    names=[]
    for proc in pathlib.Path('/proc').iterdir():
        if proc.name.isdigit():
            try:
                c=(proc/'comm').read_text(errors='replace').strip()
                if c in ('supervisord','python','python3','ollama','llama-server','uvicorn','gunicorn'):
                    names.append(c)
            except OSError:pass
    from collections import Counter
    r['process_counts']=dict(Counter(names))
except (OSError,ValueError):pass
try:
    p=subprocess.run(['nvidia-smi','--query-gpu=name,memory.used,memory.total,utilization.gpu',
                      '--format=csv,noheader,nounits'],capture_output=True,timeout=8)
    r['gpu']={'available':p.returncode==0,
              'line_count':len(p.stdout.splitlines()) if p.returncode==0 else 0}
except (OSError,subprocess.TimeoutExpired):r['gpu']={'available':False}
candidates=[
'/workspace/nox/state/nox_v24_oneprint/NOX_HELION_ONECANON_V23_PRINT.py',
'/workspace/nox/state/nox_v25_oneprint/NOX_HELION_ONECANON_V23_PRINT.py',
'/workspace/nox/control_repo/canon/NOX_HELION_ONECANON_V23_PRINT.py',
'/workspace/nox/NOX_HELION_ONECANON_V23_PRINT.py',
'/workspace/nox/canon/NOX_HELION_ONECANON_V23_PRINT.py']
expected='dcb3acbaba27f53bd175b5257855aecc146dc26f79cd255b39037247118014c3'
r['v23_sources']={}
for x in candidates:
    p=pathlib.Path(x)
    if p.is_file() and not p.is_symlink() and p.stat().st_size==4514882:
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        r['v23_sources'][p.parent.name]={'file':True,'exact_sha':h==expected}
    else:
        r['v23_sources'][p.parent.name]={'file':False}
r['owner_port_exists']=pathlib.Path('/workspace/nox/ops/nox_native_owner_port_v12.py').is_file()
r['owner_binding_exists']=pathlib.Path('/workspace/nox/state/nox_owner_auto15_binding.json').is_file()
r['drive_sync_metadata_exists']=pathlib.Path('/workspace/nox/state/drive_sync.json').is_file()
r['rclone_executable_exists']=shutil.which('rclone') is not None
r['existing_config_file_count']=len(list(pathlib.Path('/etc/supervisor/conf.d').glob('*.conf'))) if pathlib.Path('/etc/supervisor/conf.d').is_dir() else 0
print(json.dumps(r,sort_keys=True,ensure_ascii=True))
PY
