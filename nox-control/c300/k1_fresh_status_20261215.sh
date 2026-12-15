#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_FRESH_STATUS_PY'
"""One fixed encrypted observation; native Owner housekeeping is explicit."""
import base64, datetime, hashlib, hmac, json, os, re, socket, subprocess, time, zlib
from pathlib import Path
HOST = "196be165daab"
PREVIOUS_BOOT = "be476d3b-8d66-42ec-ad1f-d5316694f7c5"
REQUEST_ID = '312c704c-9ec5-4e77-856e-d89390e4e29b'
EXPIRES_UTC = '2026-12-15T02:00:00Z'
DEADLINE = datetime.datetime.fromisoformat(EXPIRES_UTC.replace("Z", "+00:00")).timestamp()
CONTEXT = "NOX_CHANNEL_REPLY_V1:" + REQUEST_ID
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==', validate=True)
REPLY_SHA = '21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'
HELPER_PINS = {'base_status': 'a97e1bb6dc080982909f21c6db543391db97f93eed3cca7192a614ce1913ba33', 'owner_status': 'a95aa3958e18e92958e9acc37a142b01f3ff17c2fec9f7f849d9e1e23624a5b7', 'queue': 'e4c16dc7a08c31abab5109fbf62bb68ac241c6e382e63b29fbe483e76c6cf00c'}
REPORT = {'schema': 'nox.k1.fresh_status_envelope.v1', 'status': 'HOLD',
    'request_id': REQUEST_ID, 'expires_utc': EXPIRES_UTC, 'identity': {},
    'direct_file_mutations': False, 'native_housekeeping_may_run': True,
    'owner_rpc_attempted': False, 'owner_rpc_count': 0, 'owner_effects_unknown': False,
    'service_actions_requested': False, 'model_requests_sent': 0,
    'private_key_contents_read': False, 'bank_contents_read': False,
    'full_nox_acceptance_verified': False}


class Hold(Exception): pass

def check(ok, code):
    if not ok: raise Hold(code)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()

def openssl(arguments, data=None, descriptors=()):
    run = subprocess.run(['/usr/bin/openssl', *arguments], input=data, capture_output=True,
        pass_fds=descriptors, timeout=15, env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
    check(run.returncode == 0, 'OPENSSL_OPERATION_FAILED')
    check(len(run.stdout) <= 4 * 1024 * 1024, 'OPENSSL_OUTPUT_LIMIT')
    return run.stdout

def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 640 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, 'REPLY_INPUT_OR_RECIPIENT')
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

"""Fixed technical status collection; no native state-file writes or service actions."""

def observe_base_status(end):
    import hashlib
    import http.client
    import json
    import os
    import re
    import shutil
    import socket
    import stat
    import subprocess
    import time
    from pathlib import Path

    names = ('nox_api_bridge', 'nox_bge_m3_embed', 'nox_cascade_draft_recovery',
        'nox_mem', 'nox_model_manager', 'nox_rerank', 'nox_runtime_activity',
        'nox_runtime_optimizer', 'nox_searxng', 'nox_subagents_scaler',
        'nox_task_admin', 'nox_web_chat_auth', 'nox_web_chat_tunnel',
        'nox_web_chat_url', 'nox_web_frontend', 'nox_web_legal',
        'nox_web_research', 'nox_web_server', 'nox_control_poll')
    stops = ('/run/nox/STOP', '/workspace/nox/STOP', '/workspace/nox/STOP_ALL',
        '/workspace/nox/state/STOP', '/workspace/nox/state/STOP_ALL',
        '/workspace/nox/state/NOX_STOP', '/workspace/nox/state/owner_stop.active',
        '/workspace/nox/state/task_admin.off', '/workspace/nox/state/nox_subagents.off',
        '/workspace/nox/state/agents.off')
    targets = {
        '/opt/nox-kombank-intake-v10e/scoped-v86-v1/policy.json': '20885908375cd685c87b461e315c1d5a92e4e5c12935c265dbbddee9ab0345e4',
        '/opt/nox-kombank-intake-v10e/scoped-v86-v1/plan.json': 'e88de362cf794f0ac184402ae43e87916ef407a7df5ce68b1fd006337fe39175',
        '/opt/nox-kombank-intake-v10e/scoped-v86-v1/activation.json': '54d4c73ae7990d891937c4ecb0ed9e38229eb2d3dd4b6fe4dc67cf3824fab56f',
        '/opt/nox-kombank-intake-v10e/scoped-load22-v1/policy.json': '898e289edb568610896f834ed3cb0f32d037b4ad60bb8f2aedae255c08ffc31f',
        '/opt/nox-kombank-intake-v10e/scoped-load22-v1/plan.json': 'e7fa52f816d30e157a8bc5d1ac723b752946c24e58c495a13d2d21810cca7f06',
        '/opt/nox-kombank-intake-v10e/scoped-load22-v1/activation.json': 'b8a56a4e9bb61a5f8609059a9311fb470e140a8ee531c379d3aebde68b718a5c'}
    result = {'schema': 'nox.k1.technical_status.v1', 'status': 'OBSERVED',
        'service_actions_requested': False, 'model_requests_sent': 0,
        'private_key_contents_read': False, 'bank_contents_read': False,
        'direct_file_mutations': False, 'recursive_search_performed': False}

    def timeout(limit):
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('STATUS_BUDGET')
        return min(limit, remaining)

    def metadata(path):
        try:
            s = os.lstat(path)
            kind = ('regular' if stat.S_ISREG(s.st_mode) else 'directory' if stat.S_ISDIR(s.st_mode)
                    else 'symlink' if stat.S_ISLNK(s.st_mode) else 'socket' if stat.S_ISSOCK(s.st_mode) else 'other')
            return {'path': path, 'status': 'OBSERVED', 'kind': kind,
                    'bytes': s.st_size, 'uid': s.st_uid, 'gid': s.st_gid,
                    'mode': format(stat.S_IMODE(s.st_mode), '04o'),
                    'device': s.st_dev, 'inode': s.st_ino, 'mtime_ns': s.st_mtime_ns}
        except FileNotFoundError:
            return {'path': path, 'status': 'ABSENT'}
        except OSError as exc:
            return {'path': path, 'status': 'UNAVAILABLE', 'error_type': type(exc).__name__}

    def file_hash(path, maximum):
        directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        fd = None
        try:
            parts = Path(path).parts
            if not parts or parts[0] != '/' or '..' in parts:
                raise ValueError('FILE_PATH')
            for part in parts[1:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
                os.close(directory)
                directory = child
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=directory)
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
                raise ValueError('FILE_SIZE_OR_TYPE')
            digest = hashlib.sha256()
            count = 0
            while True:
                timeout(1)
                chunk = os.read(fd, min(65536, maximum + 1 - count))
                if not chunk:
                    break
                count += len(chunk)
                if count > maximum:
                    raise ValueError('FILE_LIMIT')
                digest.update(chunk)
            after = os.fstat(fd)
            fields = lambda value: (value.st_dev, value.st_ino, value.st_mode,
                value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
            if fields(before) != fields(after) or count != before.st_size:
                raise ValueError('FILE_CHANGED')
            return digest.hexdigest()
        finally:
            if fd is not None:
                os.close(fd)
            os.close(directory)

    result['stop_markers'] = [metadata(path) for path in stops]
    result['scope_files'] = []
    for path, expected in targets.items():
        row = metadata(path)
        row.update(expected_sha256=expected, matches=False)
        if row.get('kind') == 'regular':
            try:
                row['sha256'] = file_hash(path, 1048576)
                row['matches'] = row['sha256'] == expected
            except Exception as exc:
                row['hash_error_type'] = type(exc).__name__
        result['scope_files'].append(row)
    result['runtime_source_pins'] = []
    for path in ('/workspace/nox/agent/nox_ops/runtime_v5.py',
                 '/workspace/nox/agent/nox_ops/subagents/operations_v5.py',
                 '/workspace/nox/agent/nox_ops/subagents/assets_v5.py'):
        row = metadata(path)
        if row.get('kind') == 'regular':
            try:
                row['sha256'] = file_hash(path, 1048576)
            except Exception as exc:
                row['hash_error_type'] = type(exc).__name__
        result['runtime_source_pins'].append(row)
    result['poller_file_hashes'] = []
    for path, cap in (
        ('/workspace/nox/ops/nox_manager/nox_control_poll.py', 1048576),
        ('/etc/supervisor/conf.d/nox_control_poll.conf', 65536),
        ('/workspace/nox/agent/nox_ops/idlefeeding_consumer_v7.py', 131072),
        ('/workspace/nox/agent/nox_ops/idlefeeding_coordinator_v7.py', 131072),
        ('/workspace/nox/config/idlefeeding.v7.json', 262144),
        ('/workspace/nox/state/task_admin/idlefeeding_v7/consumer.json', 262144),
        ('/workspace/nox/state/task_admin/idlefeeding_v7/maintenance_request.json', 262144),
        ('/workspace/nox/state/task_admin/idlefeeding_v7/launch.json', 262144),
        ('/workspace/nox/state/task_admin/idlefeeding_v7/maintenance_hold.json', 262144),
        ('/workspace/nox/state/model_assets_v5/maintenance.json', 262144)):
        row = metadata(path)
        if row.get('kind') == 'regular':
            try:
                row['sha256'] = file_hash(path, cap)
            except Exception as exc:
                row['hash_error_type'] = type(exc).__name__
        result['poller_file_hashes'].append(row)
    result['metadata_only'] = [metadata(path) for path in (
        '/opt/nox-kombank-intake-v10e/reviewer-ed25519.pem',
        '/var/lib/nox-review-v10e', '/var/lib/nox-review-v10e/ed25519.pem',
        '/var/lib/nox-kombank-v10e', '/var/lib/nox-kombank-v10e/accepted.sqlite3',
        '/var/lib/nox-kombank-v10e/accepted.sqlite3-wal',
        '/var/lib/nox-kombank-v10e/accepted.sqlite3-shm',
        '/workspace/nox/state/core/s03.db', '/workspace/nox/state/memory/nox_memory.sqlite',
        '/workspace/nox', '/workspace/nox/agent', '/workspace/nox/agent/nox_ops',
        '/workspace/nox/agent/nox_ops/task_admin_owner.py',
        '/workspace/nox/state', '/workspace/nox/state/task_admin',
        '/workspace/nox/state/task_admin/owner.identity.json',
        '/workspace/nox/state/task_admin/owner.sock',
        '/workspace/nox/state/control_hashes.json', '/workspace/nox/state/control_inflight.json',
        '/workspace/nox/control_repo/.git',
        '/workspace/nox/state/task_admin/idlefeeding_v7/coordinator_python.v9.json',
        '/usr/bin/python3.10',
        '/etc/vast_boot.d/00-00-nox-boot-resume.sh',
        '/workspace/nox/state/ops/recovery-startup-20261214/boot/BOOT_RESUME_K1.py')]

    result['supervisor'] = {'status': 'UNAVAILABLE', 'programs': []}
    try:
        cli = shutil.which('supervisorctl', path='/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin')
        if cli is None:
            raise FileNotFoundError('SUPERVISORCTL')
        cli = os.path.realpath(cli)
        info = os.lstat(cli)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o002:
            raise ValueError('SUPERVISORCTL_METADATA')
        evidence = metadata(cli)
        evidence['sha256'] = file_hash(cli, 2097152)
        call = subprocess.run([cli, 'status'], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=timeout(8), env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
        if len(call.stdout) > 65536 or len(call.stderr) > 65536:
            raise ValueError('SUPERVISOR_OUTPUT_LIMIT')
        rows = {}
        for line in call.stdout.decode('utf-8', 'replace').splitlines():
            match = re.fullmatch(r'([A-Za-z0-9_.-]{1,100})\s+(RUNNING|STOPPED|STARTING|FATAL|BACKOFF|EXITED|UNKNOWN)(.*)', line)
            if match and match[1] in names:
                row = {'name': match[1], 'state': match[2], 'pid': None}
                pid = re.search(r'\bpid ([1-9][0-9]*)\b', match[3])
                if match[2] == 'RUNNING' and pid:
                    row['pid'] = int(pid[1])
                rows[match[1]] = row
        programs = [rows.get(name, {'name': name, 'state': 'NOT_RETURNED', 'pid': None}) for name in names]
        result['supervisor'] = {'status': 'OBSERVED', 'exit_code': call.returncode,
            'cli': evidence, 'programs': programs,
            'running_nox_programs': sum(row['state'] == 'RUNNING' for row in programs)}
    except Exception as exc:
        result['supervisor']['error_type'] = type(exc).__name__

    result['http'] = {}
    for label, port, path, seconds in (
        ('body', 8104, '/health', 2), ('embedding', 8082, '/health', 2),
        ('web', 8091, '/v7/health', 10), ('memory', 18220, '/health', 2),
        ('authenticated_gateway', 18092, '/v7/health', 2)):
        row = {'port': port, 'path': path, 'http_status': None}
        connection = None
        try:
            connection = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout(seconds))
            connection.request('GET', path, headers={'User-Agent': 'NOX-C300-Status/2', 'Connection': 'close'})
            response = connection.getresponse()
            raw = response.read(65537)
            row['http_status'] = response.status
            row['response_bytes'] = len(raw)
            row['response_truncated'] = len(raw) > 65536
            row['response_sha256'] = hashlib.sha256(raw).hexdigest()
            if len(raw) <= 65536:
                try:
                    obj = json.loads(raw)
                    if type(obj) is dict and type(obj.get('ok')) is bool:
                        row['ok'] = obj['ok']
                except (ValueError, UnicodeError):
                    pass
        except Exception as exc:
            row['error_type'] = type(exc).__name__
        finally:
            if connection is not None:
                connection.close()
        result['http'][label] = row

    resources = {'cpu_count': os.cpu_count()}
    try:
        resources['available_cpu_affinity_count'] = len(os.sched_getaffinity(0))
        resources['load_average'] = list(os.getloadavg())
        mem = {}
        for line in Path('/proc/meminfo').read_text().splitlines():
            match = re.fullmatch(r'(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+([0-9]+) kB', line)
            if match:
                mem[match[1] + '_KiB'] = int(match[2])
        resources['memory'] = mem
        s = os.statvfs('/workspace')
        resources['workspace_free_bytes'] = s.f_bavail * s.f_frsize
        resources['workspace_total_bytes'] = s.f_blocks * s.f_frsize
        resources['workspace_device'] = os.stat('/workspace').st_dev
    except OSError as exc:
        resources['error_type'] = type(exc).__name__
    try:
        binary = shutil.which('nvidia-smi', path='/usr/bin:/usr/local/nvidia/bin:/bin')
        if binary is None:
            raise FileNotFoundError('NVIDIA_SMI')
        call = subprocess.run([binary, '--query-gpu=index,name,memory.total,memory.used,utilization.gpu',
            '--format=csv,noheader,nounits'], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=timeout(5), env={'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
        if len(call.stdout) > 4096 or call.returncode != 0:
            raise ValueError('GPU_QUERY_UNAVAILABLE')
        gpu = []
        for line in call.stdout.decode('ascii', 'strict').splitlines()[:16]:
            values = [value.strip() for value in line.split(',')]
            if len(values) == 5 and all(re.fullmatch(r'[0-9]+', values[i]) for i in (0, 2, 3, 4)) and len(values[1]) <= 100:
                gpu.append({'index': int(values[0]), 'name': values[1],
                    'memory_total_MiB': int(values[2]), 'memory_used_MiB': int(values[3]),
                    'utilization_percent': int(values[4])})
        resources['gpu'] = gpu
    except Exception as exc:
        resources['gpu_error_type'] = type(exc).__name__
    result['resources'] = resources
    workers = {'exact_worker_path': '/workspace/nox/agent/nox_ops/subagents/worker.py',
        'count': 0, 'scan_errors': 0, 'processes_examined': 0, 'truncated': False}
    scan_until = min(end, time.monotonic() + 2)
    try:
        with os.scandir('/proc') as entries:
            for entry in entries:
                if not entry.name.isdigit():
                    continue
                if time.monotonic() >= scan_until or workers['processes_examined'] >= 8192:
                    workers['truncated'] = True
                    break
                workers['processes_examined'] += 1
                try:
                    with open('/proc/' + entry.name + '/cmdline', 'rb') as stream:
                        raw = stream.read(8193)
                    if len(raw) > 8192:
                        workers['truncated'] = True
                        continue
                    if workers['exact_worker_path'].encode() in raw.split(b'\x00'):
                        workers['count'] += 1
                except OSError:
                    workers['scan_errors'] += 1
    except OSError:
        workers['scan_errors'] += 1
    result['worker_path_census'] = workers
    return result


"""One incumbent OwnerPort status request; its native housekeeping is explicit.

Define-only helper for the existing sealed courier. No native imports, task
registration, dispatch, lease requests, retries, or direct state-file writes.
Only aggregate fields leave the helper; the complete Owner reply is discarded.
"""


def owner_status_aggregate(expected_boot_id):
    import hashlib
    import json
    import math
    import os
    import re
    import socket
    import stat
    import struct
    import time
    import uuid
    from pathlib import Path

    root = Path('/workspace/nox/state/task_admin')
    source = Path('/workspace/nox/agent/nox_ops/task_admin_owner.py')
    expected_source = '20bcd127c072e7b755a5f0b748df5c1f6871ddebad8cdb6b6b22c511ff343f04'
    result = {'schema': 'nox.k1.owner_status_aggregate.v1', 'status': 'HOLD',
              'native_housekeeping_may_run': True, 'rpc_send_attempted': False, 'rpc_count': 0,
              'effects_unknown': False, 'retries': 0, 'registration_requested': False,
              'lease_requested': False, 'forced_eligibility': False, 'registry_file_read': False,
              'raw_owner_reply_returned': False, 'native_acceptance_asserted': False,
              'owner_source_sha256': expected_source, 'reason_coverage': 'aggregate_conditions_only'}
    connection = None
    deadline = time.monotonic() + 6

    def need(condition, reason):
        if not condition:
            raise ValueError(reason)

    def trusted_parent(path):
        for parent in reversed((path,) + tuple(path.parents)):
            info = parent.lstat()
            observed_source_directory = (
                str(parent) == '/workspace/nox/agent/nox_ops'
                and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode), info.st_dev, info.st_ino)
                == (1000, 1000, 0o755, 66307, 1125228054))
            need(stat.S_ISDIR(info.st_mode) and not info.st_mode & 0o002
                 and (info.st_uid == 0 or observed_source_directory), 'UNTRUSTED_PARENT')

    def regular(path, maximum):
        trusted_parent(path.parent)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
                 and not before.st_mode & 0o022 and before.st_size <= maximum, 'UNSAFE_INPUT_FILE')
            raw = b''
            while len(raw) <= maximum:
                part = os.read(fd, min(65536, maximum + 1 - len(raw)))
                if not part: break
                raw += part
            after = os.fstat(fd)
            fields = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
            need(len(raw) <= maximum and fields(before) == fields(after), 'INPUT_CHANGED')
            return raw
        finally:
            os.close(fd)

    def unique(pairs):
        value = dict(pairs)
        need(len(value) == len(pairs), 'DUPLICATE_JSON_KEY')
        return value

    def decode(raw):
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)

    def ticks(pid):
        text = Path('/proc', str(pid), 'stat').read_text()
        return int(text.rsplit(')', 1)[1].split()[19])

    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0

    def scalar_fields(value, names):
        if type(value) is not dict:
            return {}
        return {key: value[key] for key in names if key in value and
                (type(value[key]) is bool or number(value[key]) or value[key] is None)}

    try:
        need(os.getuid() == os.geteuid() == 0 and socket.gethostname() == '196be165daab', 'TARGET_IDENTITY')
        need(type(expected_boot_id) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', expected_boot_id) is not None and
             Path('/proc/sys/kernel/random/boot_id').read_text().strip() == expected_boot_id, 'TARGET_BOOT')
        need(hashlib.sha256(regular(source, 262144)).hexdigest() == expected_source, 'OWNER_SOURCE_CHANGED')
        identity = decode(regular(root / 'owner.identity.json', 8192))
        need(type(identity) is dict and identity.get('version') == 1 and
             type(identity.get('pid')) is int and identity['pid'] > 1 and
             type(identity.get('start_ticks')) is int and ticks(identity['pid']) == identity['start_ticks'],
             'OWNER_IDENTITY_UNPROVEN')
        socket_path = root / 'owner.sock'
        need(identity.get('socket') == str(socket_path), 'OWNER_SOCKET_BINDING')
        info = socket_path.lstat()
        need(stat.S_ISSOCK(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o077,
             'OWNER_SOCKET_IDENTITY')
        # Native status observes STOP and may reconcile leases itself. No marker
        # is removed and no permission to pull/begin/renew is requested here.
        stops = ('/run/nox/STOP', '/workspace/nox/STOP', '/workspace/nox/STOP_ALL',
                 '/workspace/nox/state/STOP', '/workspace/nox/state/STOP_ALL',
                 '/workspace/nox/state/NOX_STOP', '/workspace/nox/state/owner_stop.active',
                 '/workspace/nox/state/task_admin.off', '/workspace/nox/state/nox_subagents.off',
                 '/workspace/nox/state/agents.off')
        result['stop_marker_count'] = sum(os.path.lexists(path) for path in stops)
        result['owner_identity'] = {'pid': identity['pid'], 'start_ticks': identity['start_ticks']}
        rid = 'recovery-status-' + uuid.uuid4().hex
        request = {'v': 1, 'op': 'status', 'rid': rid, 'wid': 'recovery_observer', 'pid': os.getpid()}
        wire = json.dumps(request, sort_keys=True, separators=(',', ':')).encode('ascii') + b'\n'
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(min(2, max(.1, deadline - time.monotonic())))
        connection.connect(str(socket_path))
        peer = struct.unpack('3i', connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        need(peer[0] == identity['pid'] and peer[1] == 0 and ticks(peer[0]) == identity['start_ticks'],
             'OWNER_SOCKET_PEER_CHANGED')
        need(time.monotonic() < deadline, 'TIME_BUDGET')
        result.update(rpc_send_attempted=True, rpc_count=1, effects_unknown=True)
        connection.sendall(wire)
        raw = b''
        while b'\n' not in raw:
            remaining = deadline - time.monotonic()
            need(remaining > 0, 'TIME_BUDGET')
            connection.settimeout(remaining)
            part = connection.recv(min(65536, 262145 - len(raw)))
            need(part, 'INCOMPLETE_OWNER_FRAME')
            raw += part
            need(len(raw) <= 262144, 'OWNER_RESPONSE_LIMIT')
        frame, suffix = raw.split(b'\n', 1)
        need(not suffix.strip(), 'MULTIPLE_OWNER_FRAMES')
        reply = decode(frame)
        need(type(reply) is dict and reply.get('rid') == rid, 'OWNER_REPLY_BINDING')
        result['reply_bytes'] = len(raw)
        result['reply_sha256'] = hashlib.sha256(raw).hexdigest()
        if reply.get('ok') is not True:
            result.update(status='OWNER_STATUS_REJECTED', effects_unknown=False)
            result['error_category'] = reply.get('error') if reply.get('error') in (
                'protocol_version', 'peer_identity', 'peer_process_gone', 'worker_identity',
                'request_id', 'request_id_conflict', 'invalid_request') else 'OWNER_REJECTED'
            return result
        producer = reply.get('producer')
        need(type(producer) is dict and producer.get('pid') == identity['pid'] and
             producer.get('start_ticks') == identity['start_ticks'] and ticks(identity['pid']) == identity['start_ticks'],
             'OWNER_REPLY_PRODUCER')
        need(number(reply.get('ts')) and 0 <= time.time() - reply['ts'] <= 10, 'OWNER_REPLY_STALE')
        need(type(reply.get('acceptance_ready')) is bool, 'ACCEPTANCE_READY_TYPE')
        counts = ('ready', 'running', 'claimed', 'review', 'unknown', 'acceptance_reserved',
                  'native_accepted_count', 'accepted_registry_rows')
        need(all(type(reply.get(key)) is int and reply[key] >= 0 for key in counts), 'AGGREGATE_COUNT_TYPE')
        by_resource = reply.get('ready_by_resource')
        need(type(by_resource) is dict and all(type(by_resource.get(key)) is int and by_resource[key] >= 0
             for key in ('light', 'cpu', 'model')), 'READY_RESOURCE_TYPE')
        result.update({key: reply[key] for key in counts})
        result.update(acceptance_ready=reply['acceptance_ready'], owner_observed_at=reply['ts'],
                      ready_by_resource={key: by_resource[key] for key in ('light', 'cpu', 'model')})
        result['resources'] = scalar_fields(reply.get('resources'), ('fresh', 'resources_ok', 'pool_cap',
            'cpu_permitted', 'model_permitted', 'chat_state', 'chat_busy', 'draw_busy', 'background_slots_idle'))
        result['foreground'] = scalar_fields(reply.get('foreground'), ('roots_open', 'reserved', 'submitted', 'unknown'))
        result['runtime'] = scalar_fields(reply.get('runtime_v5'), ('active_components', 'capability_gaps', 'completed_operations'))
        idle = reply.get('idlefeeding')
        if type(idle) is dict:
            states = {'NOT_INITIALIZED', 'DISABLED', 'SATIATED', 'WAIT_IDLE', 'AWAIT_MAINTENANCE',
                      'AWAIT_RECEIPT_VERIFICATION', 'WAIT_HIGHER_PRIORITY', 'PARTIAL_SOURCE_HOLD'}
            result['idlefeeding'] = {'state': idle.get('state') if idle.get('state') in states else 'OTHER'}
            result['idlefeeding'].update({key: idle[key] for key in ('consumer_connected',
                'actionable_higher_priority', 'trained', 'corpus_is_not_model_training', 'permission_change')
                if type(idle.get(key)) is bool})
            if number(idle.get('maintenance_request_expires')):
                result['idlefeeding']['maintenance_request_expires'] = idle['maintenance_request_expires']
            metrics = idle.get('metrics')
            if type(metrics) is dict:
                result['idlefeeding']['metrics'] = {key: metrics[key] for key in ('remaining_sources',
                    'completed_sources', 'completed_batches', 'partial_sources', 'task_count',
                    'seconds_since_consumption', 'hunger_level', 'fatigue') if number(metrics.get(key))}
        result['megaprint'] = scalar_fields(reply.get('megaprint'), ('enabled', 'contracts', 'not_issued',
            'unmapped', 'ready', 'running', 'accepted', 'failed', 'waiting'))
        result['conditions'] = []
        if not reply['acceptance_ready']:
            result['conditions'].append('ACCEPTANCE_THREAD_UNAVAILABLE')
        if reply['ready'] == 0:
            result['conditions'].append('NO_ELIGIBLE_TASKS_REPORTED')
        if reply['unknown'] > 0:
            result['conditions'].append('UNRECONCILED_EFFECTS_PRESENT')
        if reply['resources'].get('chat_state') != 2 or reply['resources'].get('chat_busy') or reply['resources'].get('draw_busy'):
            result['conditions'].append('FOREGROUND_PRIORITY_MAY_FILTER_CPU_MODEL')
        result.update(status='OWNER_AGGREGATES_OBSERVED', effects_unknown=False)
    except Exception as error:
        result['status'] = 'UNKNOWN_NATIVE_HOUSEKEEPING' if result['rpc_send_attempted'] else 'HOLD'
        result['effects_unknown'] = result['rpc_send_attempted']
        reason = str(error)
        result['error_category'] = reason if isinstance(error, ValueError) and re.fullmatch(r'[A-Z0-9_]{1,80}', reason) else type(error).__name__
    finally:
        if connection is not None:
            connection.close()
    return result


"""Bounded, observational registry diagnosis for the existing K1 courier.

Define-only. No native imports, RPC, registration, lease, state writes or replay.
Only machine task metadata leaves this helper; no foreground text or code64.
Static reasons follow Owner20bcd _eligible but are not an admission decision.
"""


def observe_technical_queue(owner_status=None):
    import collections
    import hashlib
    import json
    import math
    import os
    import re
    import stat
    import time
    from pathlib import Path

    source = Path('/workspace/nox/agent/nox_ops/task_admin_owner.py')
    registry = Path('/workspace/nox/state/task_admin/registry.json')
    source_pin = '20bcd127c072e7b755a5f0b748df5c1f6871ddebad8cdb6b6b22c511ff343f04'
    kinds = {'canon_check', 'index', 'memgraph', 'dataprep', 'judge_batch', 'list_impl',
             'native_codegen', 'native_review', 'native_assets', 'native_train',
             'native_gap', 'native_corpus', 'native_feed'}
    operations = {'native_assets', 'native_gap', 'native_corpus', 'native_feed'}
    statuses = {'open', 'needs_helper', 'queued', 'paused', 'retry_wait', 'done',
                'ready_for_review', 'needs_advisor', 'needs_contract', 'blocked',
                'unknown_effect', 'running', 'claimed', 'failed', 'closed'}
    open_statuses = {'open', 'needs_helper', 'queued', 'paused', 'retry_wait'}
    phases = {0, 2, 10, 20, 30, 40, 50, 60, 65, 66, 80, 90}
    resources = {'light', 'cpu', 'model'}
    prefixes = ('asset-demand05:', 'asset-retire05:', 'corpus05:', 'scout05:',
                'judge05:', 'feed07:')
    deadline = time.monotonic() + 12
    observed_at = time.time()
    result = dict(schema='nox.k1.technical_queue_observation.v1', status='HOLD',
                  observational_only=True, live_owner_eligibility_asserted=False,
                  native_imports=0, rpc_count=0, registration_requested=False,
                  lease_requested=False, state_writes=0, forced_eligibility=False,
                  raw_registry_returned=False, foreground_fields_returned=False,
                  native_acceptance_asserted=False, source_sha256=source_pin,
                  observed_at=observed_at, candidate_limit=12)

    def need(ok, reason):
        if not ok:
            raise ValueError(reason)

    def read_regular(path, maximum):
        # Read through one O_NOFOLLOW fd. Existing group-writable project
        # ancestors are not rewritten or treated as an execution grant.
        need(path.resolve(strict=True) == path, 'INPUT_PATH_REDIRECTED')
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                 before.st_size <= maximum, 'INPUT_FILE_SHAPE')
            chunks, length = [], 0
            while True:
                need(time.monotonic() <= deadline, 'TIME_BUDGET')
                part = os.read(fd, min(1048576, maximum + 1 - length))
                if not part:
                    break
                chunks.append(part)
                length += len(part)
                need(length <= maximum, 'INPUT_SIZE_LIMIT')
            after = os.fstat(fd)
            fields = lambda x: (x.st_dev, x.st_ino, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
            need(fields(before) == fields(after) and length == before.st_size,
                 'INPUT_CHANGED_DURING_READ')
            current = path.lstat()
            return b''.join(chunks), dict(bytes=length, sha256=None, uid=before.st_uid,
                gid=before.st_gid, mode=stat.S_IMODE(before.st_mode), device=before.st_dev,
                inode=before.st_ino, mtime_ns=before.st_mtime_ns,
                path_replaced_after_read=(current.st_dev, current.st_ino) != (before.st_dev, before.st_ino))
        finally:
            os.close(fd)

    def number(x):
        return type(x) in (int, float) and math.isfinite(x)

    def canonical(x):
        return json.dumps(x, sort_keys=True, ensure_ascii=False,
                          separators=(',', ':'), allow_nan=False).encode()

    def revision(row):
        names = ('id', 'job_spec', 'source_revision', 'revision', 'verify', 'code64',
                 'dependencies', 'deps', 'source', 'kind_hint')
        return hashlib.sha256(canonical({k: v for k, v in row.items() if k in names})).hexdigest()

    def phase_of(row):
        lease = row.get('_swarm')
        return lease if isinstance(lease, dict) else {}

    def dependency_reasons(row, rows):
        deps = row.get('dependencies', row.get('deps', []))
        if not isinstance(deps, list):
            return 'DEPENDENCIES_SHAPE', {}
        counts = collections.Counter()
        for tid in deps:
            if not isinstance(tid, str):
                counts['INVALID_ID'] += 1
                continue
            dep = rows.get(tid)
            if not isinstance(dep, dict):
                counts['ABSENT'] += 1
            elif dep.get('status') != 'done':
                counts['NOT_DONE'] += 1
            elif phase_of(dep).get('phase') == 60:
                counts['ACCEPTED_60'] += 1
            elif phase_of(dep).get('phase') == 66 and (dep.get('operation_receipt') or {}).get('completed') is True:
                counts['OPERATION_DONE_66'] += 1
            else:
                counts['DONE_WITHOUT_REQUIRED_PROOF'] += 1
        blocked = any(k not in ('ACCEPTED_60', 'OPERATION_DONE_66') for k in counts)
        return ('DEPENDENCIES_UNSATISFIED' if blocked else None), dict(counts)

    def static_reason(row, rows):
        if row.get('lane') not in ('helpers', 'swarm'):
            return 'LANE_NOT_HELPERS_OR_SWARM'
        if row.get('status') not in open_statuses:
            return 'STATUS_NOT_RUNNABLE'
        lease = phase_of(row)
        hold = row.get('yield_reconciliation')
        if isinstance(hold, dict) and hold.get('replay_authorized') is False and hold.get('revision') == revision(row):
            return 'REPLAY_FENCE'
        timeout_rows = row.get('verified_timeouts') or ()
        if not isinstance(timeout_rows, (list, tuple)):
            return 'TIMEOUT_RECORD_SHAPE'
        verified_pauses = any(isinstance(x, dict) and x.get('timeout_schema') == 'nox.codegen.http-timeout.v1'
            and x.get('task') == row.get('id') and x.get('revision') == lease.get('revision')
            and x.get('pre_model_pauses') and x.get('accepted') is False for x in timeout_rows)
        if verified_pauses and lease.get('attempt', 0) >= 3 and lease.get('revision') == revision(row):
            return 'VERIFIED_TIMEOUT_BUDGET'
        if lease.get('phase') in (10, 20, 40, 60, 90):
            return 'ACTIVE_REVIEW_ACCEPTED_OR_UNKNOWN_PHASE'
        after = row.get('next_after', 0)
        if not number(after):
            return 'NEXT_AFTER_SHAPE'
        if after > observed_at:
            return 'NEXT_AFTER_IN_FUTURE'
        reason, _ = dependency_reasons(row, rows)
        if reason:
            return reason
        spec = row.get('job_spec')
        if not isinstance(spec, dict) or spec.get('version') != 1:
            return 'MISSING_OR_UNSUPPORTED_JOB_SPEC'
        if row.get('status') == 'retry_wait' and row.get('retry_plan') is not None:
            return 'RETRY_OWNER_WAL_CHECK_REQUIRED'
        if spec.get('handler') not in kinds:
            return 'HANDLER_NOT_ALLOWED'
        if spec.get('handler') == 'native_feed':
            return 'FEED_NATIVE_ADMISSION_CHECK_REQUIRED'
        if spec.get('handler') == 'native_review':
            parent = rows.get(spec.get('parent_task_id')) or {}
            prior = phase_of(parent)
            if (prior.get('phase') != 40 or prior.get('revision') != spec.get('parent_revision')
                    or prior.get('attempt') != spec.get('parent_attempt')):
                return 'REVIEW_PARENT_BINDING'
        return 'STATIC_PREREQUISITES_PASS_OWNER_ADMISSION_NOT_TESTED'

    try:
        need(os.getuid() == os.geteuid() == 0, 'ROOT_REQUIRED')
        source_bytes, source_meta = read_regular(source, 262144)
        need(hashlib.sha256(source_bytes).hexdigest() == source_pin, 'OWNER_SOURCE_CHANGED')
        raw, meta = read_regular(registry, 80 * 1048576)
        meta['sha256'] = hashlib.sha256(raw).hexdigest()
        rows = json.loads(raw)
        need(isinstance(rows, dict) and len(rows) <= 100000, 'REGISTRY_SHAPE_OR_COUNT')
        del raw, source_bytes
        counts = collections.Counter()
        by_kind, reasons = {}, collections.Counter()
        candidates, foreground_skipped, malformed, hidden_id_count = [], 0, 0, 0
        for index, (tid, row) in enumerate(rows.items()):
            if index % 256 == 0:
                need(time.monotonic() <= deadline, 'TIME_BUDGET')
            if not isinstance(row, dict):
                malformed += 1
                continue
            if row.get('_foreground'):
                foreground_skipped += 1
                continue
            spec = row.get('job_spec') or {}
            spec = spec if isinstance(spec, dict) else {}
            handler = spec.get('handler') if spec.get('handler') in kinds else 'UNBOUND_OR_OTHER'
            status = row.get('status') if row.get('status') in statuses else 'OTHER'
            p = phase_of(row).get('phase')
            phase = str(p) if type(p) is int and p in phases else 'NONE_OR_OTHER'
            try:
                reason = static_reason(row, rows)
            except (TypeError, ValueError, KeyError, AttributeError):
                reason = 'ROW_SHAPE_UNCLASSIFIED'
            counts[handler] += 1
            reasons[reason] += 1
            group = by_kind.setdefault(handler, {'status': collections.Counter(),
                       'phase': collections.Counter(), 'static_reasons': collections.Counter()})
            group['status'][status] += 1
            group['phase'][phase] += 1
            group['static_reasons'][reason] += 1
            if handler not in operations or status in ('done', 'closed'):
                continue
            if not (isinstance(tid, str) and tid == row.get('id') and tid.startswith(prefixes)
                    and re.fullmatch(r'[A-Za-z0-9_.:\-]{1,180}', tid)):
                hidden_id_count += 1
                continue
            _, deps = dependency_reasons(row, rows)
            item = dict(task_id=tid, handler=handler, status=status, phase=phase,
                        reason=reason, dependencies=deps,
                        resource=spec.get('resource') if spec.get('resource') in resources else 'OTHER',
                        effect_scope=spec.get('effect_scope') if spec.get('effect_scope') in
                            ('observation', 'staging_only', 'bounded_assets', 'bounded_training') else 'OTHER')
            for name in ('operation', 'max_attempts', 'model_id', 'source_cursor'):
                if type(spec.get(name)) is int and 0 <= spec[name] <= 1000000000:
                    item[name] = spec[name]
            for name in ('handler_sha256', 'contract_sha256', 'config_sha256', 'gap_index_sha256', 'source_sha256'):
                value = spec.get(name)
                if isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value):
                    item[name] = value
            item['attempt'] = phase_of(row).get('attempt') if type(phase_of(row).get('attempt')) is int else None
            after = row.get('next_after', 0)
            item['next_after_remaining_s'] = round(max(0, after - observed_at), 3) if number(after) else None
            candidates.append(item)
        priority = lambda x: (x['reason'] != 'STATIC_PREREQUISITES_PASS_OWNER_ADMISSION_NOT_TESTED',
                              x['status'] not in open_statuses, x['handler'], x['task_id'])
        candidates.sort(key=priority)
        result.update(status='REGISTRY_OBSERVATION_COMPLETE', registry=meta, total_rows=len(rows),
                      foreground_rows_skipped=foreground_skipped, malformed_rows=malformed,
                      handler_counts=dict(counts), static_reason_counts=dict(reasons),
                      by_handler={k: {n: dict(c) for n, c in v.items()} for k, v in by_kind.items()},
                      technical_candidates=candidates[:12], technical_candidates_total=len(candidates),
                      candidates_truncated=len(candidates) > 12,
                      non_machine_operational_ids_omitted=hidden_id_count,
                      registry_snapshot_age_s=max(0, observed_at - meta['mtime_ns'] / 1e9),
                      elapsed_s=round(time.monotonic() - deadline + 12, 3))
        if isinstance(owner_status, dict):
            result['owner_context'] = {k: owner_status[k] for k in ('ready', 'acceptance_ready', 'owner_epoch', 'stop_epoch')
                if k in owner_status and (type(owner_status[k]) is bool or number(owner_status[k]))}
        return result
    except Exception as exc:
        allowed = {'TIME_BUDGET', 'INPUT_FILE_SHAPE', 'INPUT_CHANGED_DURING_READ', 'INPUT_SIZE_LIMIT', 'INPUT_PATH_REDIRECTED',
                   'REGISTRY_SHAPE_OR_COUNT', 'ROOT_REQUIRED', 'OWNER_SOURCE_CHANGED'}
        reason = str(exc) if isinstance(exc, ValueError) and str(exc) in allowed else type(exc).__name__
        result.update(reason=reason, elapsed_s=round(time.monotonic() - deadline + 12, 3))
        return result


def read_identity():
    return {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid(),
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

def main():
    live = read_identity()
    REPORT['identity'] = live
    check(time.time() < DEADLINE, 'REQUEST_EXPIRED')
    check(live['hostname'] == HOST and live['uid'] == live['euid'] == 0, 'TARGET_IDENTITY')
    check(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', live['boot_id']) is not None, 'BOOT_ID_FORMAT')
    detail = {'schema': 'nox.k1.fresh_status.detail.v1', 'request_id': REQUEST_ID,
        'expires_utc': EXPIRES_UTC, 'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'identity': live, 'boot_changed_since_20261214': live['boot_id'] != PREVIOUS_BOOT,
        'helper_sha256': HELPER_PINS, 'direct_file_mutations': False,
        'native_housekeeping_may_run': True, 'service_actions_requested': False,
        'model_requests_sent': 0, 'private_key_contents_read': False,
        'bank_contents_read': False, 'full_nox_acceptance_verified': False}
    end = time.monotonic() + 70
    detail['technical_status'] = observe_base_status(end)
    if end - time.monotonic() > 8:
        detail['owner_status'] = owner_status_aggregate(live['boot_id'])
    else:
        detail['owner_status'] = {'schema': 'nox.k1.owner_status_aggregate.v1', 'status': 'HOLD',
            'rpc_send_attempted': False, 'rpc_count': 0, 'effects_unknown': False,
            'native_housekeeping_may_run': True, 'error_category': 'OUTER_TIME_BUDGET'}
    owner = detail['owner_status']
    REPORT.update(owner_rpc_attempted=owner['rpc_send_attempted'],
                  owner_rpc_count=owner['rpc_count'], owner_effects_unknown=owner['effects_unknown'])
    if end - time.monotonic() > 14:
        detail['technical_queue'] = observe_technical_queue(owner)
    else:
        detail['technical_queue'] = {'schema': 'nox.k1.technical_queue_observation.v1',
            'status': 'HOLD', 'reason': 'OUTER_TIME_BUDGET', 'rpc_count': 0, 'state_writes': 0,
            'observational_only': True, 'live_owner_eligibility_asserted': False}
    detail['identity_after'] = read_identity()
    detail['identity_stable'] = detail['identity_after'] == live
    detail['elapsed_seconds'] = round(70 - (end - time.monotonic()), 3)
    plain = canonical(detail)
    check(len(plain) <= 1024 * 1024, 'STATUS_DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(plain, 6))
    REPORT.update(status='ENCRYPTED_STATUS_READY', recipient_public_sha256=REPLY_SHA,
        envelope=envelope, envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 1024 * 1024 - 1024, 'STATUS_ENVELOPE_LIMIT')

if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        REPORT.pop('envelope', None)
        REPORT.pop('envelope_sha256', None)
        REPORT.update(status='HOLD', reason=str(exc) if isinstance(exc, Hold) else type(exc).__name__)
    print('NOX_K1_FRESH_STATUS ' + canonical(REPORT).decode('ascii'), flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_STATUS_READY' else 75)
NOX_FRESH_STATUS_PY
