#!/usr/bin/env bash
# Prepared source only. No installation, repair, start, stop, or ledger creation.
# This file is separate from the sealed, fixed k1_ping.sh payload.
set -euo pipefail
exec python3 -I -B - <<'PY'
import csv
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import socket
import stat
import subprocess

SYSTEM_PATH = '/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/sbin:/usr/local/bin'
REQUESTS = '/var/lib/nox-channel-v1/requests'
META_PATHS = [
    '/workspace/nox', REQUESTS, '/opt/nox-channel-v1',
    '/workspace/nox/runners/r01/run.sh',
    '/workspace/nox/runners/r01/bin/Runner.Listener',
    '/workspace/nox/runners/r01/.runner',
    '/workspace/nox/runners/r01/.credentials',
    '/workspace/nox/runners/r01/.credentials_rsaparams',
    '/run/nox/STOP',
    '/workspace/nox/STOP',
    '/var/lib/nox-channel-v1/runner_guard.disabled',
    '/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem',
]
HASH_PATHS = [
    '/opt/nox-channel-v1/receiver.py',
    '/opt/nox-channel-v1/transport.py',
    '/opt/nox-channel-v1/runner_guard.py',
    '/etc/supervisor/conf.d/nox_channel_runner_guard.conf',
    '/etc/supervisor/conf.d/nox_runners.conf',
]


def failure(exc):
    return {'status': 'UNAVAILABLE', 'error_type': type(exc).__name__,
            'errno': getattr(exc, 'errno', None)}


def metadata(path):
    result = {'path': path}
    try:
        st = os.lstat(path)
        kind = ('directory' if stat.S_ISDIR(st.st_mode) else
                'regular' if stat.S_ISREG(st.st_mode) else
                'symlink' if stat.S_ISLNK(st.st_mode) else 'other')
        result.update(status='OBSERVED', exists=True, kind=kind,
                      size=st.st_size, uid=st.st_uid, gid=st.st_gid,
                      mode=format(stat.S_IMODE(st.st_mode), '04o'),
                      device=st.st_dev, inode=st.st_ino,
                      link_count=st.st_nlink, mtime_ns=st.st_mtime_ns)
        if path == REQUESTS and kind == 'directory':
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                count, subdirs, truncated = 0, 0, False
                with os.scandir(fd) as entries:
                    for entry in entries:
                        if count == 10000:
                            truncated = True
                            break
                        count += 1
                        if entry.is_dir(follow_symlinks=False):
                            subdirs += 1
                result.update(entry_count=count, entry_count_truncated=truncated,
                              real_subdirs_count=subdirs)
            finally:
                os.close(fd)
    except FileNotFoundError:
        result.update(status='ABSENT', exists=False)
    except Exception as exc:
        result.update(failure(exc))
    return result


def source_hash(path):
    result = metadata(path)
    if result.get('kind') != 'regular':
        return result
    directory = None
    fd = None
    try:
        directory = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        parts = pathlib.PurePosixPath(path).parts[1:]
        for part in parts[:-1]:
            next_fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                              | os.O_CLOEXEC, dir_fd=directory)
            os.close(directory)
            directory = next_fd
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                     | os.O_CLOEXEC, dir_fd=directory)
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or not 1 <= before.st_size <= 4194304:
            result['hash_status'] = 'UNSUPPORTED_TYPE_OR_SIZE'
            return result
        digest, total = hashlib.sha256(), 0
        while total <= 4194304:
            block = os.read(fd, min(65536, 4194305 - total))
            if not block:
                break
            total += len(block)
            digest.update(block)
        after = os.fstat(fd)
        fields = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
        if total != before.st_size or any(getattr(before, k) != getattr(after, k)
                                         for k in fields):
            result['hash_status'] = 'CHANGED_DURING_READ'
        else:
            result.update(hash_status='OBSERVED', sha256=digest.hexdigest())
    except Exception as exc:
        result['hash_error'] = failure(exc)
    finally:
        if fd is not None:
            os.close(fd)
        if directory is not None:
            os.close(directory)
    return result


def filesystem_status():
    try:
        workspace = os.stat('/workspace')
        root = os.stat('/')
        space = os.statvfs('/workspace')
        unit = space.f_frsize or space.f_bsize
        return {'status': 'OBSERVED', 'path': '/workspace',
                'workspace_device': workspace.st_dev, 'root_device': root.st_dev,
                'same_device': workspace.st_dev == root.st_dev,
                'total_bytes': space.f_blocks * unit,
                'free_bytes': space.f_bfree * unit,
                'available_bytes': space.f_bavail * unit}
    except Exception as exc:
        return failure(exc)


def capture(name, arguments, timeout):
    program = shutil.which(name, path=SYSTEM_PATH)
    if program is None:
        return {'status': 'UTILITY_UNAVAILABLE'}, None
    try:
        proc = subprocess.run([program, *arguments], stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=timeout, check=False,
                              env={'PATH': SYSTEM_PATH, 'LC_ALL': 'C', 'LANG': 'C'})
        if len(proc.stdout) > 262144:
            return {'status': 'OUTPUT_LIMIT', 'returncode': proc.returncode}, None
        return {'status': 'OBSERVED', 'returncode': proc.returncode}, proc.stdout.decode('utf-8', 'replace')
    except Exception as exc:
        return failure(exc), None


def supervisor_status():
    result, output = capture('supervisorctl', ['status'], 12)
    result['programs'] = []
    result['unparsed_line_count'] = 0
    if output is not None:
        pattern = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_.:-]{0,127})\s+'
                             r'(STOPPED|STARTING|RUNNING|BACKOFF|STOPPING|EXITED|FATAL|UNKNOWN)'
                             r'(?:\s+pid\s+([0-9]+)(?:,|\s|$))?')
        for line in output.splitlines():
            if not line.strip():
                continue
            match = pattern.match(line)
            if match is None:
                result['unparsed_line_count'] += 1
                continue
            result['programs'].append({'name': match[1], 'state': match[2],
                                       'pid': int(match[3]) if match[3] else None})
    return result


def gpu_status():
    args = ['--query-gpu=index,name,utilization.gpu,memory.used,memory.total',
            '--format=csv,noheader,nounits']
    result, output = capture('nvidia-smi', args, 8)
    result['devices'] = []
    result['unparsed_line_count'] = 0
    if output is not None:
        for row in csv.reader(output.splitlines()):
            try:
                if len(row) != 5:
                    raise ValueError()
                row = [value.strip() for value in row]
                if not re.fullmatch(r'[A-Za-z0-9 .()/_+-]{1,128}', row[1]):
                    raise ValueError()
                values = [float(value) if re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value)
                          else None for value in row[2:]]
                result['devices'].append({'index': int(row[0]), 'name': row[1],
                                          'utilization_percent': values[0],
                                          'memory_used_mib': values[1],
                                          'memory_total_mib': values[2]})
            except (ValueError, TypeError):
                result['unparsed_line_count'] += 1
    return result


identity = {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid()}
try:
    with open('/proc/sys/kernel/random/boot_id', 'r', encoding='ascii') as stream:
        value = stream.read(65).strip()
    identity['boot_id'] = value if re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', value) else None
    identity['boot_id_status'] = 'OBSERVED' if identity['boot_id'] else 'UNRECOGNIZED'
except Exception as exc:
    identity['boot_id_error'] = failure(exc)

report = {
    'schema': 'nox.k1.readonly_inventory.v1',
    'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope': 'METADATA_SOURCE_HASHES_SUPERVISOR_STATES_GPU_METRICS',
    'identity': identity,
    'filesystem': filesystem_status(),
    'paths': [metadata(path) for path in META_PATHS],
    'source_hashes': [source_hash(path) for path in HASH_PATHS],
    'supervisor': supervisor_status(),
    'gpu': gpu_status(),
    'native_mutation_attempted': False,
    'workload_acceptance_verified': False,
}
print('NOX_K1_READ_ONLY_INVENTORY ' + json.dumps(report, sort_keys=True, ensure_ascii=True))
PY
