#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_CLEANUP_INVENTORY_PY'
"""One fixed metadata inventory and encrypted technical readback; no cleanup."""
import base64, datetime, hashlib, hmac, json, os, re, socket, subprocess, time, zlib
from pathlib import Path

REQUEST_ID = '063c6cda-8f39-4f71-a010-d247358d5749'
EXPIRES_UTC = '2026-12-15T03:00:00Z'
HELPER_PINS = {'cleanup_inventory': 'b4d318dd64e4822a17e66ce1b372be4f045c602b6da1bafb93fe61b260533a11', 'web_modules_services': 'a3d5c23e99167b5861555d1c098db8d4210b047493cba44ac4abe1c7a22ba93e'}
REPLY_SHA = '21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==',validate=True)
HOST = '196be165daab'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPORT = dict(schema='nox.k1.cleanup_inventory_envelope.v1',status='HOLD',request_id=REQUEST_ID,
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


"""Define-only bounded technical cleanup inventory; no deletion or runtime import."""


def cleanup_inventory():
    import base64
    import datetime
    import hashlib
    import heapq
    import json
    import os
    import re
    import stat
    import time
    from pathlib import Path, PurePosixPath

    root = Path('/workspace/nox')
    started = time.monotonic()
    end = started + 28
    candidate_roots = [str(root / p) for p in (
        'models/synergy37', 'models/spec', 'models/staging', 'models/big',
        'build/llama.cpp', 'build/stable-diffusion.cpp', 'vendor/src', 'vendor/bin_dl')]
    fixed_refs = [str(root / p) for p in (
        'config/model_assets.v5.json', 'config/managed_fast_backends.v1.json',
        'config/serving_profiles.v6.json', 'state/task_admin/serving_profile.v6.json',
        'state/nox_manager/fast_backends.v1.json')]
    report = dict(schema='nox.k1.cleanup.inventory.v1',
        observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        candidate_roots=candidate_roots, metadata_only_large_files=True,
        large_file_bytes_hashed=0, state_writes=False, deletions=0,
        owner_rpc_count=0, model_requests_sent=0, native_modules_imported=False,
        environ_read=False, private_key_contents_read=False,
        candidates_are_unclassified=True, deletion_allowlist_created=False,
        references=[], pending_registry={}, state_catalogs=[], manager_source=None,
        candidates=[], process_references=[], errors=[], truncation_reasons=[])
    read_budget = 80 * 1024**2
    read_bytes = 0
    reference_nodes = 0
    source_sha = '49ba631d738cd120203474670ceda1e5de1c055d2a794c0ff0c2be730de2cd86'
    source_path = str(root / 'ops/nox_manager/nox_manager_loop.py')
    excluded_parts = {'secrets', '.git', '__pycache__', 'node_modules', 'history',
        'backups', 'backup', 'snapshots', 'private_state'}
    known_ids = re.compile(r'^MODEL-[0-9]{3,6}$')
    digest_pattern = re.compile(r'^[0-9a-f]{40}(?:[0-9a-f]{24})?$')
    safe_key = re.compile(r'^[A-Za-z0-9_.-]{1,128}$')
    sensitive_key = re.compile(r'(password|credential|secret|token|private.?key|authorization)', re.I)

    class Limit(Exception):
        pass

    def bounded():
        if time.monotonic() >= end:
            raise Limit('TIME_LIMIT')

    def truncate(reason):
        if reason not in report['truncation_reasons']:
            report['truncation_reasons'].append(reason)

    def error(scope, exc):
        if len(report['errors']) < 64:
            report['errors'].append(dict(scope=scope, error_type=type(exc).__name__))
        else:
            truncate('ERROR_REPORT_LIMIT')

    def metadata(path, s):
        return dict(path=str(path), device=s.st_dev, inode=s.st_ino,
            uid=s.st_uid, gid=s.st_gid, mode=format(stat.S_IMODE(s.st_mode), '04o'),
            nlink=s.st_nlink, bytes=s.st_size, allocated_bytes=s.st_blocks * 512,
            mtime_ns=s.st_mtime_ns, ctime_ns=s.st_ctime_ns,
            kind='regular' if stat.S_ISREG(s.st_mode) else
                 'directory' if stat.S_ISDIR(s.st_mode) else
                 'symlink' if stat.S_ISLNK(s.st_mode) else 'other')

    def identity(s):
        return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
                s.st_size, s.st_mtime_ns, s.st_ctime_ns)

    def parent(path):
        p = PurePosixPath(path)
        if not p.is_absolute() or '..' in p.parts:
            raise ValueError('PATH')
        fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            for name in p.parts[1:-1]:
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                os.close(fd)
                fd = child
            return fd
        except BaseException:
            os.close(fd)
            raise

    def read_regular(path, cap):
        nonlocal read_bytes
        bounded()
        directory = parent(path)
        fd = None
        try:
            fd = os.open(Path(path).name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=directory)
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or before.st_size > cap:
                raise ValueError('REGULAR_FILE_LIMIT')
            if read_bytes + before.st_size > read_budget:
                raise Limit('READ_BYTE_LIMIT')
            blocks = []
            count = 0
            while count <= cap:
                bounded()
                block = os.read(fd, min(65536, cap + 1 - count))
                if not block:
                    break
                blocks.append(block)
                count += len(block)
            raw = b''.join(blocks)
            read_bytes += len(raw)
            after = os.fstat(fd)
            live = os.stat(Path(path).name, dir_fd=directory, follow_symlinks=False)
            if count != before.st_size or identity(before) != identity(after) or identity(before) != identity(live):
                raise ValueError('READ_IDENTITY_CHANGED')
            return raw, before
        finally:
            if fd is not None:
                os.close(fd)
            os.close(directory)

    def open_directory(path):
        directory = parent(path)
        try:
            fd = os.open(Path(path).name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                         dir_fd=directory)
            return fd, os.fstat(fd)
        finally:
            os.close(directory)

    def projected(value, key='', depth=0):
        # Preserve technical path/model/pin relationships, never arbitrary strings.
        nonlocal reference_nodes
        reference_nodes += 1
        if reference_nodes > 150000 or depth > 24:
            raise Limit('REFERENCE_NODE_LIMIT')
        if reference_nodes % 256 == 0:
            bounded()
        if isinstance(value, dict):
            result = {}
            for k, v in value.items():
                if not isinstance(k, str) or not safe_key.fullmatch(k) or sensitive_key.search(k):
                    continue
                p = projected(v, k, depth + 1)
                if p is not None and p not in ({}, []):
                    result[k] = p
            return result
        if isinstance(value, list):
            if len(value) > 10000:
                raise Limit('REFERENCE_LIST_LIMIT')
            return [x for x in (projected(v, key, depth + 1) for v in value) if x is not None and x not in ({}, [])]
        if isinstance(value, str):
            if len(value) > 2048:
                return None
            p = PurePosixPath(value)
            if '..' not in p.parts and (value.startswith('/workspace/nox/') or
                    value.startswith(('models/', 'build/', 'vendor/'))):
                if not sensitive_key.search(value):
                    return value
            if digest_pattern.fullmatch(value) or known_ids.fullmatch(value):
                return value
            if key in {'schema', 'tier', 'state', 'status', 'phase', 'role', 'kind', 'resource', 'handler'} and re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', value):
                return value
            if key in {'repo', 'repository'} and re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', value):
                return value
            if key in {'file', 'filename', 'local_path', 'path'} and not p.is_absolute() and '..' not in p.parts and re.fullmatch(r'[A-Za-z0-9_./+ -]{1,512}', value):
                return value
            return None
        if type(value) in (bool, int, float) and key in {
                'id', 'model_id', 'model_ids', 'required_models', 'asset_id', 'asset_ids',
                'bytes', 'size', 'size_bytes', 'pid', 'start_ticks', 'dev', 'ino', 'device',
                'inode', 'uid', 'gid', 'mode', 'nlink', 'mtime_ns', 'ctime_ns', 'phase',
                'profile_code', 'default_profile_code', 'code', 'enabled', 'ready', 'loaded',
                'complete', 'completed', 'present', 'verified', 'cleanup_authorized',
                'download_allowed', 'offset', 'downloaded_bytes', 'remaining_bytes', 'finished'}:
            return value
        return None

    def reference(path, cap=1024**2):
        try:
            raw, s = read_regular(path, cap)
            data = json.loads(raw)
            report['references'].append(dict(**metadata(path, s), sha256=hashlib.sha256(raw).hexdigest(),
                projection=projected(data), original_json_returned=False))
        except FileNotFoundError:
            report['references'].append(dict(path=path, status='ABSENT'))
        except Limit as exc:
            truncate(str(exc))
        except Exception as exc:
            error(path, exc)

    try:
        rs = root.lstat()
        if not stat.S_ISDIR(rs.st_mode):
            raise ValueError('ROOT_DIRECTORY')
        report['root'] = metadata(root, rs)
        fs = os.statvfs(root)
        report['filesystem'] = dict(total_bytes=fs.f_blocks * fs.f_frsize,
            free_bytes=fs.f_bavail * fs.f_frsize, device=rs.st_dev)
        for path in fixed_refs:
            reference(path)
        for rel in ('state/nox_manager', 'state/model_assets_v5'):
            directory = root / rel
            catalog = dict(path=str(directory), entries=0, json_selected=0, truncated=False)
            report['state_catalogs'].append(catalog)
            directory_fd = None
            try:
                directory_fd, directory_info = open_directory(str(directory))
                if directory_info.st_dev != rs.st_dev:
                    raise ValueError('STATE_CATALOG_DEVICE')
                with os.scandir(directory_fd) as entries:
                    for entry in entries:
                        bounded()
                        catalog['entries'] += 1
                        if catalog['entries'] > 2048 or catalog['json_selected'] >= 512:
                            catalog['truncated'] = True
                            truncate('STATE_CATALOG_LIMIT:' + rel)
                            break
                        if entry.is_symlink() or not entry.is_file(follow_symlinks=False) or not entry.name.endswith('.json'):
                            continue
                        if rel.endswith('model_assets_v5') and not re.fullmatch(r'(?:partial-|asset-|retired-|MODEL-)[A-Za-z0-9_.-]+\.json', entry.name):
                            continue
                        if sensitive_key.search(entry.name):
                            continue
                        path = str(directory / entry.name)
                        if path in fixed_refs:
                            continue
                        catalog['json_selected'] += 1
                        reference(path, 256 * 1024)
            except FileNotFoundError:
                catalog['status'] = 'ABSENT'
            except Limit as exc:
                catalog['truncated'] = True
                truncate(str(exc))
            except Exception as exc:
                error(str(directory), exc)
            finally:
                if directory_fd is not None:
                    os.close(directory_fd)

        # Only model-related projections of nonterminal tasks leave the server.
        path = str(root / 'state/task_admin/registry.json')
        try:
            raw, s = read_regular(path, 64 * 1024**2)
            registry = json.loads(raw)
            if not isinstance(registry, dict):
                raise ValueError('REGISTRY_SHAPE')
            pending = dict(**metadata(path, s), sha256=hashlib.sha256(raw).hexdigest(),
                tasks_observed=len(registry), matches=[], truncated=False,
                raw_registry_returned=False, unknown_tasks_excluded=False)
            report['pending_registry'] = pending
            def contains_reference(value, depth=0):
                if depth > 24:
                    raise Limit('PENDING_REFERENCE_DEPTH')
                if isinstance(value, dict):
                    if any(k in value for k in ('model_id', 'model_ids', 'required_models', 'asset_id', 'asset_ids',
                            'model_path', 'checkpoint_path', 'profile_code', 'serving_profile')):
                        return True
                    return any(contains_reference(v, depth + 1) for v in value.values())
                if isinstance(value, list):
                    return any(contains_reference(v, depth + 1) for v in value)
                return isinstance(value, str) and (known_ids.fullmatch(value) is not None or
                    any(value.startswith(origin + '/') for origin in candidate_roots) or value.startswith('models/'))
            for tid, task in registry.items():
                bounded()
                if not isinstance(task, dict):
                    continue
                lease = task.get('_swarm') or {}
                status = task.get('status')
                if status in ('done', 'cancelled', 'canceled') and lease.get('phase') != 90:
                    continue
                spec = task.get('job_spec') or {}
                if not isinstance(spec, dict):
                    continue
                has_model = contains_reference(spec)
                if not has_model and spec.get('handler') not in ('native_assets', 'native_train'):
                    continue
                if len(pending['matches']) >= 512:
                    pending['truncated'] = True
                    truncate('PENDING_MODEL_REFERENCE_LIMIT')
                    break
                pending['matches'].append(dict(task_id_sha256=hashlib.sha256(str(tid).encode()).hexdigest(),
                    status=status if isinstance(status, str) and re.fullmatch('[a-z_]{1,40}', status) else 'OTHER',
                    phase=lease.get('phase') if type(lease.get('phase')) is int else None,
                    job_spec=projected(spec)))
        except Limit as exc:
            truncate(str(exc))
        except Exception as exc:
            error('pending_model_registry', exc)

        # The exact current manager source resolves any additional configuration paths offline.
        try:
            raw, s = read_regular(source_path, 67920)
            digest = hashlib.sha256(raw).hexdigest()
            row = dict(**metadata(source_path, s), sha256=digest, expected_sha256=source_sha,
                exact_match=len(raw) == 67920 and digest == source_sha, code_executed=False)
            if row['exact_match']:
                row['content_b64'] = base64.b64encode(raw).decode('ascii')
            report['manager_source'] = row
        except Exception as exc:
            error('fixed_manager_source', exc)

        heap = []
        scanned = 0
        scan_end = min(end - 7, time.monotonic() + 10)
        for origin in candidate_roots:
            stack = [Path(origin)]
            while stack:
                bounded()
                if scanned >= 100000 or time.monotonic() >= scan_end:
                    truncate('CANDIDATE_ENTRY_OR_TIME_LIMIT')
                    break
                directory = stack.pop()
                directory_fd = None
                try:
                    directory_fd, info = open_directory(str(directory))
                    if not stat.S_ISDIR(info.st_mode) or info.st_dev != rs.st_dev:
                        continue
                    with os.scandir(directory_fd) as entries:
                        for entry in entries:
                            scanned += 1
                            if scanned >= 100000 or time.monotonic() >= scan_end:
                                truncate('CANDIDATE_ENTRY_OR_TIME_LIMIT')
                                break
                            if entry.name in excluded_parts:
                                continue
                            s = entry.stat(follow_symlinks=False)
                            if s.st_dev != rs.st_dev or stat.S_ISLNK(s.st_mode):
                                continue
                            p = directory / entry.name
                            if stat.S_ISDIR(s.st_mode):
                                stack.append(p)
                            elif stat.S_ISREG(s.st_mode) and s.st_size >= 64 * 1024**2:
                                item = (s.st_blocks * 512, str(p), metadata(p, s))
                                if len(heap) < 96:
                                    heapq.heappush(heap, item)
                                elif item[:2] > heap[0][:2]:
                                    heapq.heapreplace(heap, item)
                except Exception as exc:
                    error(str(directory), exc)
                finally:
                    if directory_fd is not None:
                        os.close(directory_fd)
            if 'CANDIDATE_ENTRY_OR_TIME_LIMIT' in report['truncation_reasons']:
                break
        report['candidate_entries_scanned'] = scanned
        report['candidates'] = [item[2] for item in sorted(heap, reverse=True)]
        paths = {row['path'] for row in report['candidates']}
        inodes = {(row['device'], row['inode']): row['path'] for row in report['candidates']}
        mapped_inodes = {(os.major(row['device']), os.minor(row['device']), row['inode']): row['path']
                         for row in report['candidates']}
        census = dict(processes_observed=0, stable_processes=0, unreadable_fields=0,
            pid_limit=4096, fd_limit_per_pid=2048, maps_limit_bytes=2 * 1024**2,
            environ_read=False, raw_cmdline_returned=False, complete=False)
        report['process_census'] = census

        def start_ticks(pid):
            try:
                fields = Path('/proc', str(pid), 'stat').read_text().rsplit(')', 1)[1].split()
                return None if fields[0] in ('X', 'Z') else int(fields[19])
            except (OSError, ValueError, IndexError):
                return None

        for entry in os.scandir('/proc'):
            bounded()
            if not entry.name.isdigit():
                continue
            census['processes_observed'] += 1
            if census['processes_observed'] > 4096:
                truncate('PROCESS_COUNT_LIMIT')
                break
            pid = int(entry.name)
            before = start_ticks(pid)
            if before is None:
                continue
            found = {}
            proc = Path('/proc') / entry.name
            try:
                with os.scandir(proc / 'fd') as fds:
                    for count, item in enumerate(fds):
                        bounded()
                        if count >= 2048:
                            truncate('PROCESS_FD_LIMIT')
                            break
                        try:
                            info = os.stat(item.path)
                            match = inodes.get((info.st_dev, info.st_ino))
                            if match:
                                found.setdefault(match, set()).add('open_fd_inode')
                        except FileNotFoundError:
                            pass
            except OSError:
                if start_ticks(pid) == before:
                    census['unreadable_fields'] += 1
            try:
                with (proc / 'maps').open('rb') as stream:
                    maps = stream.read(2 * 1024**2 + 1)
                if len(maps) > 2 * 1024**2:
                    truncate('PROCESS_MAPS_LIMIT')
                else:
                    for line in maps.splitlines():
                        fields = line.split(None, 5)
                        if len(fields) >= 5:
                            try:
                                major, minor = fields[3].split(b':', 1)
                                match = mapped_inodes.get((int(major, 16), int(minor, 16), int(fields[4])))
                                if match:
                                    found.setdefault(match, set()).add('mmap_device_inode')
                            except (ValueError, TypeError):
                                census['unreadable_fields'] += 1
                        if len(fields) == 6:
                            name = os.fsdecode(fields[5]).removesuffix(' (deleted)')
                            if name in paths:
                                found.setdefault(name, set()).add('mmap_path')
            except OSError:
                if start_ticks(pid) == before:
                    census['unreadable_fields'] += 1
            # Only technical candidate path references are retained; no environment reads.
            try:
                with (proc / 'cmdline').open('rb') as stream:
                    argv = stream.read(65537)
                if len(argv) > 65536:
                    truncate('PROCESS_ARGV_LIMIT')
                else:
                    for name in paths:
                        if name.encode() in argv:
                            found.setdefault(name, set()).add('argv_path')
            except OSError:
                if start_ticks(pid) == before:
                    census['unreadable_fields'] += 1
            if start_ticks(pid) == before:
                census['stable_processes'] += 1
                for name, kinds in found.items():
                    report['process_references'].append(dict(path=name, pid=pid,
                        start_ticks=before, kinds=sorted(kinds)))
            elif found:
                truncate('PROCESS_CHANGED_DURING_REFERENCED_SCAN')
        census['complete'] = not any(x.startswith('PROCESS_') for x in report['truncation_reasons']) and census['unreadable_fields'] == 0
    except Limit as exc:
        truncate(str(exc))
    except Exception as exc:
        error('inventory', exc)
    report['elapsed_seconds'] = round(time.monotonic() - started, 3)
    report['technical_file_bytes_read'] = read_bytes
    report['truncated'] = bool(report['truncation_reasons'])
    # Fail closed on output expansion; the courier supplies authenticated encryption.
    raw = json.dumps(report, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()
    if len(raw) > 2 * 1024**2:
        report['references'] = []
        report['pending_registry'] = {'status': 'OUTPUT_LIMIT', 'raw_registry_returned': False}
        report['manager_source'] = None
        report['process_references'] = []
        truncate('OUTPUT_LIMIT')
        report['truncated'] = True
    return report


"""One fixed source and named-service observation; never imports native sources."""


def observe_web_modules_services():
    import base64
    import hashlib
    import json
    import os
    from pathlib import Path
    import re
    import stat
    import subprocess
    import time

    end = time.monotonic() + 12
    result = dict(schema='nox.k1.web_modules_services_observation.v1',status='OBSERVED',
        native_source_imports=0,native_mutations=0,model_requests=0,files=[],supervisor_configs=[],metadata_only=[])
    sources = [('/workspace/nox/web/pkg/server/' + name + '.py',262144) for name in (
        'web_services_bootstrap','web_model_admission','draft_adviser','web_model_recipe',
        'web_chat_model_boundary','service_routes_v7','runtime_views')]
    sources.append(('/workspace/nox/imgsvc/flux2_canonical.py',131072))
    names = ('nox_api_bridge','nox_bge_m3_embed','nox_cascade_draft_recovery','nox_mem',
        'nox_model_manager','nox_rerank','nox_runtime_activity','nox_runtime_optimizer',
        'nox_searxng','nox_subagents_scaler','nox_task_admin','nox_web_chat_auth',
        'nox_web_chat_tunnel','nox_web_chat_url','nox_web_frontend','nox_web_legal',
        'nox_web_research','nox_web_server','nox_control_poll','nox_flux2_canon',
        'nox_stt_cpu_canon','nox_tts_stream_canon','nox_ru_en')

    def metadata(path):
        try:
            s = os.lstat(path)
            kind = ('regular' if stat.S_ISREG(s.st_mode) else 'directory' if stat.S_ISDIR(s.st_mode)
                else 'symlink' if stat.S_ISLNK(s.st_mode) else 'other')
            return dict(path=str(path),status='OBSERVED',kind=kind,bytes=s.st_size,uid=s.st_uid,
                gid=s.st_gid,mode=format(stat.S_IMODE(s.st_mode),'04o'),device=s.st_dev,
                inode=s.st_ino,nlink=s.st_nlink,mtime_ns=s.st_mtime_ns)
        except FileNotFoundError:
            return dict(path=str(path),status='ABSENT')
        except OSError as exc:
            return dict(path=str(path),status='UNAVAILABLE',error_type=type(exc).__name__)

    def read(path, cap):
        if time.monotonic() >= end:
            raise TimeoutError('WEB_OBSERVATION_BUDGET')
        directory = os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        fd = None
        try:
            parts = Path(path).parts
            if not parts or parts[0] != '/' or '..' in parts:
                raise ValueError('PATH')
            for name in parts[1:-1]:
                nxt = os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=directory)
                os.close(directory)
                directory = nxt
            fd = os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=directory)
            s = os.fstat(fd)
            if not stat.S_ISREG(s.st_mode) or s.st_size > cap:
                raise ValueError('FILE_TYPE_SIZE')
            raw = bytearray()
            while len(raw) <= cap:
                chunk = os.read(fd,min(65536,cap+1-len(raw)))
                if not chunk:
                    break
                raw.extend(chunk)
            fields = lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mode,x.st_uid,x.st_gid,x.st_mtime_ns,x.st_ctime_ns)
            if fields(s) != fields(os.fstat(fd)) or fields(s) != fields(os.stat(parts[-1],dir_fd=directory,follow_symlinks=False)) or len(raw) != s.st_size:
                raise ValueError('FILE_READ_RACE')
            return bytes(raw)
        finally:
            if fd is not None:
                os.close(fd)
            os.close(directory)

    for path, cap in sources:
        row = metadata(path)
        try:
            raw = read(path,cap)
            row.update(sha256=hashlib.sha256(raw).hexdigest(),content_b64=base64.b64encode(raw).decode())
        except Exception as exc:
            row['error_type'] = type(exc).__name__
        result['files'].append(row)
    for path in ('/workspace/nox/state/core/chat_presence.coverage.json',
        '/workspace/nox/state/task_admin/idlefeeding_v7/maintenance_request.json'):
        row = metadata(path)
        try:
            raw = read(path,65536)
            row['sha256'] = hashlib.sha256(raw).hexdigest()
            value = json.loads(raw)
            if path.endswith('/maintenance_request.json'):
                allowed = (type(value) is dict and value.get('schema') == 'nox.idlefeeding.maintenance.v7' and
                    value.get('task_id') == 'feed07:d2b022946b04dc3c8553f528:0' and
                    value.get('config_sha256') == 'e5640563b4eb74c7543024a5ac77783ffd3c7c5a0a7ddb8bbd66844aed1ac699' and
                    value.get('source_sha256') == 'd2b022946b04dc3c8553f528f3b2b5fc8cc7af575e294f2270102ea3adf4a165')
                row['machine_task_scope_verified'] = allowed
                if allowed:
                    row['content_b64'] = base64.b64encode(raw).decode()
                else:
                    row['content_suppressed_reason'] = 'TASK_SCOPE_MISMATCH'
            else:
                row['expected_sha256'] = 'eed08d2a9f86bdf04bea3d8180a6cc171013bf01f1b371f31931514951d8f06b'
                row['matches_expected'] = row['sha256'] == row['expected_sha256']
                row['content_b64'] = base64.b64encode(raw).decode()
        except Exception as exc:
            row['error_type'] = type(exc).__name__
        result['files'].append(row)
    try:
        folder = Path('/etc/supervisor/conf.d')
        fd = os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            files = sorted(name for name in os.listdir(fd) if name.endswith('.conf'))
        finally:
            os.close(fd)
        result['supervisor_config_count'] = len(files)
        result['supervisor_config_truncated'] = len(files) > 96
        for name in files[:96]:
            path = folder / name
            row = metadata(path)
            try:
                row['sha256'] = hashlib.sha256(read(path,131072)).hexdigest()
            except Exception as exc:
                row['error_type'] = type(exc).__name__
            result['supervisor_configs'].append(row)
    except Exception as exc:
        result['supervisor_config_error_type'] = type(exc).__name__
    for path in (
        '/dev/shm/nox-canon-stage.S3UmvjNP/flux2-klein-4b/NOX-STAGED.json',
        '/workspace/nox/voice_models/whisper-large-v3-turbo',
        '/workspace/nox/voice/ru_RU-dmitri-medium.onnx',
        '/workspace/nox/voice_models/es_ES-davefx-medium.onnx'):
        result['metadata_only'].append(metadata(path))
    try:
        cli = '/usr/local/bin/supervisorctl'
        if hashlib.sha256(read(cli,2097152)).hexdigest() != 'e8ffed288e3e5b627ece3cd753e1f7d49e186e5a8b4787733bb2902f164ae95e':
            raise ValueError('SUPERVISORCTL_PIN')
        call = subprocess.run([cli,'-c','/etc/supervisor/supervisord.conf','status'],stdin=subprocess.DEVNULL,
            capture_output=True,timeout=max(0.1,min(5,end-time.monotonic())),
            env={'PATH':'/usr/local/bin:/usr/bin:/bin','LANG':'C','LC_ALL':'C'})
        if len(call.stdout) > 65536 or len(call.stderr) > 65536:
            raise ValueError('SUPERVISOR_OUTPUT_LIMIT')
        rows = {}
        for line in call.stdout.decode('utf-8','replace').splitlines():
            m = re.fullmatch(r'([A-Za-z0-9_.-]{1,100})\s+(RUNNING|STARTING|STOPPED|FATAL|BACKOFF|EXITED|UNKNOWN)(.*)',line)
            if m and m[1] in names:
                pid = re.search(r'\bpid ([1-9][0-9]*)\b',m[3])
                rows[m[1]] = dict(name=m[1],state=m[2],pid=int(pid[1]) if pid else None)
        result['supervisor'] = dict(exit_code=call.returncode,programs=[rows.get(name,
            dict(name=name,state='NOT_RETURNED',pid=None)) for name in names],
            stderr_sha256=hashlib.sha256(call.stderr).hexdigest())
    except Exception as exc:
        result['supervisor'] = dict(error_type=type(exc).__name__)
    result['elapsed_seconds'] = round(12-(end-time.monotonic()),3)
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
    detail = dict(schema='nox.k1.cleanup_inventory.detail.v1',request_id=REQUEST_ID,
        expires_utc=EXPIRES_UTC,identity=live,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        helper_pins=HELPER_PINS,direct_file_mutations=False,deletions=0,
        owner_rpc_count=0,model_requests_sent=0,service_actions_requested=False,
        full_nox_acceptance_verified=False)
    detail['cleanup_inventory'] = cleanup_inventory()
    detail['web_modules_services'] = observe_web_modules_services()
    detail['identity_after'] = identity()
    detail['identity_stable'] = detail['identity_after'] == live
    detail['elapsed_seconds'] = round(time.monotonic()-started,3)
    raw = canonical(detail)
    check(len(raw) <= 3 * 1024**2, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(raw,6))
    REPORT.update(status='ENCRYPTED_INVENTORY_READY',recipient_public_sha256=REPLY_SHA,
        envelope=envelope,envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 4 * 1024**2 - 1024, 'ENVELOPE_LIMIT')


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        REPORT.pop('envelope',None)
        REPORT.pop('envelope_sha256',None)
        REPORT.update(status='HOLD',reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)
    print('NOX_K1_CLEANUP_INVENTORY ' + canonical(REPORT).decode('ascii'),flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_INVENTORY_READY' else 75)

NOX_CLEANUP_INVENTORY_PY
