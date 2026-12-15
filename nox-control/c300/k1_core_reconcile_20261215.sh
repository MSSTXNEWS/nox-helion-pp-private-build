#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_CORE_RECONCILE_PY'
"""One fixed post-HOLD process and configuration readback; no native actions."""
import base64, datetime, hashlib, hmac, json, os, re, socket, subprocess, time, zlib
from pathlib import Path

REQUEST_ID = '21a373c1-3904-4117-9ddc-f10613294fbc'
EXPIRES_UTC = '2026-12-15T04:00:00Z'
HELPER_PINS = {'core_reconcile': 'aa296b077efd30e57d63ffcf247de224040e41e68f1c56279a9cd5dd13c49f18'}
REPLY_SHA = '21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==',validate=True)
HOST = '196be165daab'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPORT = dict(schema='nox.k1.core_reconcile_envelope.v1',status='HOLD',request_id=REQUEST_ID,
    expires_utc=EXPIRES_UTC,identity={},direct_file_mutations=False,deletions=0,
    owner_rpc_count=0,model_requests_sent=0,service_actions_requested=False,
    full_nox_acceptance_verified=False)


class Hold(Exception):
    pass


def check(condition, reason):
    if not condition:
        raise Hold(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()


def openssl(arguments, data=None, descriptors=()):
    run = subprocess.run(['/usr/bin/openssl', *arguments], input=data, capture_output=True,
        pass_fds=descriptors, timeout=15, env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
    check(run.returncode == 0, 'OPENSSL_OPERATION_FAILED')
    check(len(run.stdout) <= 4 * 1024 * 1024, 'OPENSSL_OUTPUT_LIMIT')
    return run.stdout

def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 3 * 1024 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, 'REPLY_INPUT_OR_RECIPIENT')
    aes, iv, mac = os.urandom(32), os.urandom(16), os.urandom(32)
    public_fd = os.memfd_create('nox-reply-public', flags=os.MFD_CLOEXEC)
    try:
        check(os.write(public_fd, REPLY_PUBLIC) == len(REPLY_PUBLIC), 'PUBLIC_KEY_MEMORY_WRITE')
        os.lseek(public_fd, 0, os.SEEK_SET)
        wrapped = openssl(['pkeyutl', '-encrypt', '-pubin', '-inkey', '/proc/self/fd/' + str(public_fd),
            '-pkeyopt', 'rsa_padding_mode:oaep', '-pkeyopt', 'rsa_oaep_md:sha256',
            '-pkeyopt', 'rsa_mgf1_md:sha256'], aes + iv + mac, (public_fd,))
    finally: os.close(public_fd)
    ciphertext = openssl(['enc', '-aes-256-cbc', '-e', '-nosalt', '-K', aes.hex(), '-iv', iv.hex()], raw)
    result = {'schema': 'nox.aci.confidential-transport.v1', 'context': CONTEXT,
        'recipient_public_sha256': REPLY_SHA, 'plaintext_sha256': sha(raw), 'plaintext_bytes': len(raw),
        'encrypted_key_b64': base64.b64encode(wrapped).decode('ascii'),
        'ciphertext_b64': base64.b64encode(ciphertext).decode('ascii')}
    result['hmac_sha256'] = hmac.new(mac, canonical(result), hashlib.sha256).hexdigest()
    return result


"""Fixed post-HOLD observation; no native imports, process or service mutation."""


def observe_core_reconcile():
    import base64
    import hashlib
    import json
    import math
    import os
    from pathlib import Path
    import re
    import stat
    import subprocess
    import time

    started = time.monotonic()
    end = started + 18
    names = ('nox_web_server','nox_task_admin','nox_model_manager','nox_control_poll','nox_subagents_scaler')
    config_pins = {
        'nox_web_server.conf':'dc6c44bb4c68c856a23dffb97bbd2fd9a602690e91fd7f435780c06d1ef3cb90',
        'nox_task_admin.conf':'08181cb0e147affa63edd8665b712b09c2ba284c8d929ddf2604ec6c2f0072e1',
        'nox_model_manager.conf':'91f0cbe14c5a639ebcde8922d5e1bdd31015c83f846a3b8c9933325ff9c4757b',
        'nox_control_poll.conf':'375ac368e97c85f388b40e8460c0f66fac1211759903110e02cb5bda67aeaf7e',
        'nox_subagents.conf':'275c105e201afdb56fa356ad75f3ad31d42e8174eea470f8417e0a9dad7c10bf'}
    historical_roots = [15648,25550,16278,316182,25630]
    scripts = {
        '/workspace/nox/ops/web_services/run_web.py',
        '/workspace/nox/web/pkg/server/web_server.py',
        '/workspace/nox/agent/nox_ops/task_admin_owner.py',
        '/workspace/nox/ops/nox_manager/nox_manager_loop.py',
        '/workspace/nox/ops/nox_manager/nox_control_poll.py',
        '/workspace/nox/agent/nox_ops/subagents/scaler.py',
        '/workspace/nox/agent/nox_ops/subagents/worker.py'}
    web_scripts = {'/workspace/nox/ops/web_services/run_web.py','/workspace/nox/web/pkg/server/web_server.py'}
    modules = {'web.pkg.server.web_server','pkg.server.web_server','web_server'}
    result = dict(schema='nox.k1.core_reconcile_observation.v1',files=[],
        direct_file_mutations=False,owner_rpc_count=0,model_requests_sent=0,service_actions_requested=False,
        historical_pid_references=historical_roots,historical_pid_identity_assumed=False,
        limits=dict(seconds=18,processes=4096,fd_entries=32768,fd_entries_per_process=2048,selected_processes=256))

    def sha(raw):
        return hashlib.sha256(raw).hexdigest()

    def metadata(path):
        try:
            s = os.lstat(path)
            return dict(path=str(path),status='OBSERVED',regular=stat.S_ISREG(s.st_mode),
                symlink=stat.S_ISLNK(s.st_mode),uid=s.st_uid,gid=s.st_gid,mode=format(stat.S_IMODE(s.st_mode),'04o'),
                device=s.st_dev,inode=s.st_ino,bytes=s.st_size,mtime_ns=s.st_mtime_ns)
        except FileNotFoundError:
            return dict(path=str(path),status='ABSENT')
        except OSError as exc:
            return dict(path=str(path),status='UNAVAILABLE',error_type=type(exc).__name__)

    def read(path,cap):
        if time.monotonic() >= end:
            raise TimeoutError('READ_BUDGET')
        parts = Path(path).parts
        if not parts or parts[0] != '/' or '..' in parts:
            raise ValueError('PATH')
        directory = os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        fd = None
        try:
            for name in parts[1:-1]:
                nxt = os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=directory)
                os.close(directory)
                directory = nxt
            fd = os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=directory)
            s = os.fstat(fd)
            if not stat.S_ISREG(s.st_mode) or s.st_size > cap:
                raise ValueError('TYPE_OR_SIZE')
            raw = bytearray()
            while len(raw) <= cap:
                chunk = os.read(fd,min(65536,cap+1-len(raw)))
                if not chunk:
                    break
                raw.extend(chunk)
            identity = lambda a:(a.st_dev,a.st_ino,a.st_size,a.st_mode,a.st_uid,a.st_gid,a.st_mtime_ns,a.st_ctime_ns)
            if len(raw) > cap or len(raw) != s.st_size or identity(s) != identity(os.fstat(fd)) or identity(s) != identity(os.stat(parts[-1],dir_fd=directory,follow_symlinks=False)):
                raise ValueError('READ_RACE_OR_LIMIT')
            return bytes(raw)
        finally:
            if fd is not None:
                os.close(fd)
            os.close(directory)

    for basename,pin in config_pins.items():
        path = '/etc/supervisor/conf.d/'+basename
        row = metadata(path)
        row['expected_sha256'] = pin
        try:
            raw = read(path,65536)
            row.update(sha256=sha(raw),matches_expected=sha(raw)==pin,content_b64=base64.b64encode(raw).decode())
        except Exception as exc:
            row['error_type'] = type(exc).__name__
        result['files'].append(row)
    path = '/workspace/nox/ops/web_services/run_web.py'
    row = metadata(path)
    try:
        raw = read(path,65536)
        row.update(sha256=sha(raw),content_b64=base64.b64encode(raw).decode())
    except Exception as exc:
        row['error_type'] = type(exc).__name__
    result['files'].append(row)

    current_roots = set()
    try:
        cli = '/usr/local/bin/supervisorctl'
        if sha(read(cli,2097152)) != 'e8ffed288e3e5b627ece3cd753e1f7d49e186e5a8b4787733bb2902f164ae95e':
            raise ValueError('SUPERVISORCTL_PIN')
        cfg = '/etc/supervisor/supervisord.conf'
        cfg_sha = sha(read(cfg,131072))
        if cfg_sha != 'fcead12b4dcb7f56b31d223f1cfa89792bd6e8008f78708a831b41fab9ece25d':
            raise ValueError('SUPERVISOR_CONFIG_PIN')
        call = subprocess.run([cli,'-c',cfg,'status']+list(names),stdin=subprocess.DEVNULL,
            capture_output=True,timeout=min(5,max(0.1,end-time.monotonic())),
            env={'PATH':'/usr/local/bin:/usr/bin:/bin','LANG':'C','LC_ALL':'C'})
        if max(len(call.stdout),len(call.stderr)) > 65536:
            raise ValueError('SUPERVISOR_OUTPUT_LIMIT')
        rows = {}
        for line in call.stdout.decode('utf-8','replace').splitlines():
            match = re.fullmatch(r'([A-Za-z0-9_.-]{1,100})\s+(RUNNING|STARTING|STOPPED|FATAL|BACKOFF|EXITED|UNKNOWN)(.*)',line)
            if match and match[1] in names:
                pid = re.search(r'\bpid ([1-9][0-9]*)\b',match[3])
                number = int(pid[1]) if pid else None
                rows[match[1]] = dict(name=match[1],state=match[2],pid=number)
                if number:
                    current_roots.add(number)
        result['supervisor'] = dict(exit_code=call.returncode,config_sha256=cfg_sha,
            programs=[rows.get(name,dict(name=name,state='NOT_RETURNED',pid=None)) for name in names],
            stderr_sha256=sha(call.stderr),stdout_sha256=sha(call.stdout))
    except Exception as exc:
        result['supervisor'] = dict(error_type=type(exc).__name__)

    presence_path = '/workspace/nox/state/core/chat_presence.json'
    presence = metadata(presence_path)
    try:
        raw = read(presence_path,262144)
        value = json.loads(raw)
        if type(value) is not dict:
            raise ValueError('PRESENCE_SCHEMA')
        presence['sha256'] = sha(raw)
        presence['technical'] = {k:v for k,v in value.items() if k in {
            'pid','start_ticks','ts','active_count','active_requests','active_turns','last_activity_ts',
            'started_at','idle_seconds','sequence','draining','coverage_complete'} and
            (type(v) is bool or type(v) is int or (type(v) is float and math.isfinite(v)))}
    except Exception as exc:
        presence['error_type'] = type(exc).__name__
    result['web_presence'] = presence

    def proc_read(pid,name,cap):
        with open('/proc/'+str(pid)+'/'+name,'rb') as stream:
            raw = stream.read(cap+1)
        if len(raw) > cap:
            raise ValueError('PROC_LIMIT')
        return raw

    def proc_stat(pid):
        raw = proc_read(pid,'stat',8192).decode('utf-8','replace')
        fields = raw[raw.rfind(')')+2:].split()
        if len(fields) < 20:
            raise ValueError('PROC_STAT')
        return dict(pid=pid,state=fields[0],ppid=int(fields[1]),pgrp=int(fields[2]),session=int(fields[3]),start_ticks=int(fields[19]))

    port_rows = []
    port_inodes = set()
    for name in ('tcp','tcp6'):
        try:
            with open('/proc/net/'+name,'rb') as stream:
                raw = stream.read(524289)
            if len(raw) > 524288:
                raise ValueError('SOCKET_TABLE_LIMIT')
            for line in raw.decode('ascii','replace').splitlines()[1:]:
                fields = line.split()
                if len(fields) >= 10 and fields[3] == '0A' and int(fields[1].rsplit(':',1)[1],16) == 8091:
                    inode = int(fields[9])
                    port_inodes.add(inode)
                    port_rows.append(dict(family=name,port=8091,address_hex=fields[1].split(':')[0],inode=inode,uid=int(fields[7])))
        except Exception as exc:
            result.setdefault('socket_table_errors',[]).append(dict(family=name,error_type=type(exc).__name__))
    result['listen_8091'] = port_rows

    table = {}
    proc_errors = {}
    fd_errors = {}
    web_matches = set()
    owners = set()
    fd_count = 0
    truncated = False
    pids = sorted(int(name) for name in os.listdir('/proc') if name.isdecimal())
    result['proc_entries_seen'] = len(pids)
    if len(pids) > 4096:
        truncated = True
    for pid in pids[:4096]:
        if time.monotonic() >= end:
            truncated = True
            break
        try:
            row = proc_stat(pid)
            raw = proc_read(pid,'cmdline',65536)
            argv = [x.decode('utf-8','replace') for x in raw.split(b'\0') if x]
            matched = [x for x in argv if x in scripts]
            module = [argv[i+1] for i in range(len(argv)-1) if argv[i] == '-m' and argv[i+1] in modules]
            row['command_technical'] = dict(executable_basename=os.path.basename(argv[0])[:80] if argv else None,
                script_tokens=matched,module_tokens=module,argc=len(argv),inline_python='-c' in argv,cmdline_sha256=sha(raw))
            if web_scripts.intersection(matched) or module:
                web_matches.add(pid)
            table[pid] = row
        except Exception as exc:
            proc_errors[pid] = type(exc).__name__
            continue
        if port_inodes and fd_count < 32768:
            try:
                with os.scandir('/proc/'+str(pid)+'/fd') as entries:
                    count = 0
                    for entry in entries:
                        if fd_count >= 32768 or count >= 2048 or time.monotonic() >= end:
                            truncated = True
                            break
                        count += 1
                        fd_count += 1
                        try:
                            target = os.readlink(entry.path)
                            match = re.fullmatch(r'socket:\[([0-9]+)\]',target)
                            if match and int(match[1]) in port_inodes:
                                owners.add(pid)
                                row.setdefault('listen_8091_inodes',[]).append(int(match[1]))
                        except FileNotFoundError:
                            continue
            except Exception as exc:
                fd_errors[pid] = type(exc).__name__
        elif port_inodes:
            truncated = True
    seeds = set(historical_roots)|current_roots|web_matches|owners
    selected = set(seeds)
    for _ in range(16):
        added = {pid for pid,row in table.items() if row['ppid'] in selected}
        if added <= selected:
            break
        selected |= added
    descendants = set(selected)
    for _ in range(8):
        selected |= {table[pid]['ppid'] for pid in tuple(selected) if pid in table and table[pid]['ppid'] > 0}
    if len(selected) > 256:
        truncated = True
    ordered = sorted(seeds) + sorted(selected-seeds)
    records = []
    for pid in ordered[:256]:
        row = dict(table.get(pid,dict(pid=pid,status='NOT_OBSERVED',error_type=proc_errors.get(pid))))
        row['selection'] = [label for label,group in (
            ('CURRENT_SUPERVISOR_PID',current_roots),('HISTORICAL_PID_REFERENCE',set(historical_roots)),
            ('EXACT_WEB_COMMAND',web_matches),('PORT_8091_OWNER',owners),('SCOPED_DESCENDANT',descendants-seeds),
            ('ANCESTOR',selected-descendants)) if pid in group]
        try:
            current = proc_stat(pid)
            row['incarnation_stable'] = current['start_ticks'] == row.get('start_ticks')
            row['state_after'] = current['state']
            row['ppid_after'] = current['ppid']
            row['exe'] = os.readlink('/proc/'+str(pid)+'/exe')
        except Exception as exc:
            row['recheck_error_type'] = type(exc).__name__
        if pid in fd_errors:
            row['fd_error_type'] = fd_errors[pid]
        records.append(row)
    result.update(processes=records,port_8091_owner_pids=sorted(owners),exact_web_command_pids=sorted(web_matches),
        proc_stat_error_count=len(proc_errors),fd_error_count=len(fd_errors),fd_entries_read=fd_count,
        census_truncated=truncated,port_ownership_census_complete=not truncated and not fd_errors and not proc_errors,
        status='OBSERVED_PARTIAL' if truncated or proc_errors or fd_errors else 'OBSERVED',
        elapsed_seconds=round(time.monotonic()-started,3))
    return result



def identity():
    return dict(hostname=socket.gethostname(),uid=os.getuid(),euid=os.geteuid(),
        boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip())


def main():
    live = identity()
    REPORT['identity'] = live
    check(live['hostname'] == HOST and live['uid'] == live['euid'] == 0, 'TARGET_IDENTITY')
    check(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',live['boot_id']) is not None, 'BOOT_FORMAT')
    check(time.time() < datetime.datetime.fromisoformat(EXPIRES_UTC.replace('Z','+00:00')).timestamp(), 'REQUEST_EXPIRED')
    started = time.monotonic()
    detail = dict(schema='nox.k1.core_reconcile.detail.v1',request_id=REQUEST_ID,
        expires_utc=EXPIRES_UTC,identity=live,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        helper_pins=HELPER_PINS,direct_file_mutations=False,deletions=0,
        owner_rpc_count=0,model_requests_sent=0,service_actions_requested=False,
        full_nox_acceptance_verified=False)
    detail['core_reconcile'] = observe_core_reconcile()
    detail['identity_after'] = identity()
    detail['identity_stable'] = detail['identity_after'] == live
    detail['elapsed_seconds'] = round(time.monotonic()-started,3)
    raw = canonical(detail)
    check(len(raw) <= 3 * 1024**2, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(raw,6))
    REPORT.update(status='ENCRYPTED_RECONCILE_READY',recipient_public_sha256=REPLY_SHA,
        envelope=envelope,envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 4 * 1024**2 - 1024, 'ENVELOPE_LIMIT')


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        REPORT.pop('envelope',None)
        REPORT.pop('envelope_sha256',None)
        REPORT.update(status='HOLD',reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)
    print('NOX_K1_CORE_RECONCILE ' + canonical(REPORT).decode('ascii'),flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_RECONCILE_READY' else 75)

NOX_CORE_RECONCILE_PY
