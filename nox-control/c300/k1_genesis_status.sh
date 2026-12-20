#!/bin/bash
set -eu
python3 -I -B - <<'PYTHON'
import os,sys,stat,hashlib,json,subprocess,pathlib,time,socket,importlib.util,zlib
if os.geteuid()!=0 or socket.gethostname()!='196be165daab' or time.time() >= 1797810349: raise SystemExit(75)
root=pathlib.Path('/workspace/nox')
if not root.is_dir() or root.is_symlink(): raise SystemExit(75)
path=pathlib.Path('/opt/nox-channel-v1/transport.py')
raw=path.read_bytes()
if hashlib.sha256(raw).hexdigest()!='a0e74adfa3301676f05b35ddaf94ef63c2a17e496cfd6abb301fd72d397ccef5': raise SystemExit(75)
spec=importlib.util.spec_from_file_location('nox_transport',path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
p=subprocess.run(['supervisorctl','status'],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=12)
services=[]
for line in p.stdout.splitlines():
 a=line.split()
 if len(a)>=2 and a[1] in ('RUNNING','STOPPED','STARTING','BACKOFF','FATAL','EXITED','UNKNOWN','STOPPING'):
  services.append({'name':a[0],'state':a[1]})
files={}
for name in ('agent/nox_ops/task_admin_owner.py','agent/nox_ops/genesis_contracts.py','agent/nox_ops/nox_supermind_ten_algorithms_v1.py','agent/nox_ops/subagents/scaler.py','agent/nox_ops/acceptance_hook.py','webserve/genesis/scene.js'):
 f=root/name
 if f.is_file() and not f.is_symlink() and f.stat().st_size<=2000000:
  files[name]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size}
# Existing service health and path identity only, no request payloads or credentials.
detail={'hostname':socket.gethostname(),'boot_sha256':hashlib.sha256(pathlib.Path('/proc/sys/kernel/random/boot_id').read_bytes().strip()).hexdigest(),'services':services,'files':files,'free_bytes':os.statvfs(root).f_bavail*os.statvfs(root).f_frsize,'state':'OBSERVED','supervisor_rc':p.returncode}
envelope=mod.encrypt(zlib.compress(json.dumps(detail,sort_keys=True).encode()),"-----BEGIN PUBLIC KEY-----\nMIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAwsFRopu5O0jGWB2VuN9o\nvbMVbF8hUu2xpVdMQpCjoFPfRO3Bq99AksGAuB3aDyJw6L1xquwFovkA4N4uyjdB\niIMoPxld668TLJq7prKBL7xrYORrWxdERxiuy2VY5gFDSueRBs7Snupdyd3XL0dS\n0S5mrxwZPkHlh/fA/EOKA2Dr09f7mq/kEi9cLZ4Kb1NvEhyPu7gCv9J17wW+r4Wh\nsjfwy9D/OFlnt+5FvEAeq5XWs9qSiJaUMyjrEbgeScnG7ODJqwMpqnXdc0gHOSje\nC/TocpFyr5stMhxs1aQ+6W0V9nktO3VjqFFuJfCZYWgRj3tP1I0mgrqM1yV3Jrkp\nswIDAQAB\n-----END PUBLIC KEY-----\n",'NOX_CHANNEL_REPLY_V1:genesis-ix-status-1797807949')
print('NOX_K1_GENESIS_STATUS '+json.dumps({'request_id':'genesis-ix-status-1797807949','envelope':envelope},sort_keys=True,separators=(',',':')))
PYTHON
