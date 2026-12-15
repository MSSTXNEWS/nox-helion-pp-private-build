#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_FEED_OWNER_RECONCILE_PY'
"""One fixed reconciliation after an unknown Owner reply; one incumbent Owner status operation."""
import base64, datetime, hashlib, hmac, json, os, re, socket, subprocess, time, zlib
from pathlib import Path

REQUEST_ID = '4290fb1a-b510-484a-a47b-5711a46de236'
EXPIRES_UTC = '2026-12-15T04:00:00Z'
HELPER_PINS = {'core_status': '6d28d0437aae92ccee1433a576fd44c2cedeacbd189f0c13657260d503f82aed'}
REPLY_SHA = '21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==',validate=True)
HOST = '196be165daab'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPORT = dict(schema='nox.k1.feed_owner_reconcile_envelope.v1',status='HOLD',request_id=REQUEST_ID,
    expires_utc=EXPIRES_UTC,identity={},direct_file_mutations=False,deletions=0,
    owner_rpc_count=0,rpc_send_attempted=False,native_housekeeping_may_run=True,effects_unknown=False,
    model_requests_sent=0,service_actions_requested=False,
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
    raw = b''
    frame_eof = False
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
            if not part:
                frame_eof = True
                raise ValueError('INCOMPLETE_OWNER_FRAME')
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
        result['admission'] = scalar_fields(reply.get('admission'), ('active', 'drained', 'pid', 'pid_start', 'created', 'expires', 'remaining_s'))
        admission = reply.get('admission') or {}
        if type(admission) is dict and type(admission.get('drain_id')) is str and re.fullmatch(r'[A-Za-z0-9_.:-]{1,150}', admission['drain_id']):
            result['admission']['drain_id'] = admission['drain_id']
        result['resource_producer'] = scalar_fields((reply.get('resources') or {}).get('producer'), ('pid', 'start_ticks'))
        if number((reply.get('resources') or {}).get('ts')):
            result['resource_snapshot_age_seconds'] = time.time() - reply['resources']['ts']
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
        result['frame_received_bytes'] = len(raw)
        result['frame_received_sha256'] = hashlib.sha256(raw).hexdigest()
        result['frame_newline_received'] = b'\n' in raw
        result['frame_eof_received'] = frame_eof
        result['frame_limit_bytes'] = 262144
        if connection is not None:
            connection.close()
    return result


def observe_feed_progress(expected_boot_id):
    """One existing Owner status and fixed technical files; no new runtime action.

    The Owner status operation may perform its ordinary housekeeping. File
    observations are individual stable snapshots, not a transaction. No corpus,
    S03 fact text, key, bank or raw registry is returned; no model or completion is fabricated.
    """
    import hashlib
    import http.client
    import json
    import math
    import os
    import re
    import socket
    import stat
    import subprocess
    import time
    from pathlib import Path

    root = Path('/workspace/nox')
    state = root / 'state/task_admin/idlefeeding_v7'
    task = 'feed07:d2b022946b04dc3c8553f528:0'
    source = 'd2b022946b04dc3c8553f528f3b2b5fc8cc7af575e294f2270102ea3adf4a165'
    config = 'ac8866c11aa2349fd582267a0fd43bebe589b6934428e9f638cae5a121022546'
    revision = 'ea1a8360fef546697fec03c048b50e19799897240c6d3a23e822108382d137c8'
    policy = '74ca33780697b10f33a42c0bd61e96ed77a5b7f404d3ed67586f62f7d8bec24f'
    deadline = time.monotonic() + 25
    consumed = 0
    documents = {}
    result = dict(schema='nox.k1.feed_progress_observation.v1', status='HOLD',
        observed_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), task_id=task,
        source_sha256=source, expected_config_sha256=config, expected_task_revision=revision,
        expected_policy_sha256=policy, owner_rpc_count=0, rpc_send_attempted=False,
        native_housekeeping_may_run=True, effects_unknown=False, direct_state_writes=False,
        registry_file_read=False, raw_owner_reply_returned=False, memory_text_returned=False,
        model_requests_sent=0, service_actions_requested=False, retries=0,
        native_feed_completion_asserted=False, training_or_weight_change_asserted=False,
        files={}, snapshot_is_atomic=False)

    def need(ok, reason):
        if not ok:
            raise ValueError(reason)

    def remaining(limit):
        need(time.monotonic() < deadline, 'TIME_BUDGET')
        return max(.1, min(limit, deadline - time.monotonic()))

    def unique(pairs):
        value = dict(pairs)
        need(len(value) == len(pairs), 'DUPLICATE_JSON_KEY')
        return value

    def stable(path, cap, observed_cli=False):
        nonlocal consumed
        remaining(1)
        fd = None
        parent = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            need(path.is_absolute() and '..' not in path.parts, 'FIXED_PATH')
            for part in path.parts[1:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                dir_fd=parent)
                os.close(parent)
                parent = child
                info = os.fstat(parent)
                need(info.st_uid == 0 and not info.st_mode & 0o002, 'UNTRUSTED_STATE_PARENT')
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                         dir_fd=parent)
            before = os.fstat(fd)
            exact_cli_mode = (observed_cli and path == Path('/usr/local/bin/supervisorctl')
                and before.st_uid == before.st_gid == 0 and stat.S_IMODE(before.st_mode) == 0o775)
            need(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
                 and (not before.st_mode & 0o022 or exact_cli_mode)
                 and before.st_size <= cap, 'UNSAFE_INPUT_FILE')
            raw = bytearray()
            while len(raw) <= cap:
                remaining(1)
                part = os.read(fd, min(65536, cap + 1 - len(raw)))
                if not part:
                    break
                raw.extend(part)
                consumed += len(part)
                need(consumed <= 1048576, 'TOTAL_READ_LIMIT')
            identity = lambda info: (info.st_dev, info.st_ino, info.st_uid, info.st_gid,
                info.st_mode, info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
            need(len(raw) == before.st_size and identity(before) == identity(os.fstat(fd)) ==
                 identity(os.stat(path.name, dir_fd=parent, follow_symlinks=False)), 'INPUT_CHANGED')
            return bytes(raw), before
        finally:
            if fd is not None:
                os.close(fd)
            os.close(parent)

    def number(value):
        return type(value) in (int, float) and math.isfinite(value) and value >= 0

    def fields(value):
        if type(value) is not dict:
            return {}
        out = {}
        numeric = ('ts', 'started', 'finished', 'launched', 'created', 'expires', 'cancelled',
            'completed_at', 'verified_at', 'pid', 'start_ticks', 'parent_pid', 'parent_start_ticks',
            'caller_pid', 'owner_epoch', 'stop_epoch', 'sequence', 'source_cursor', 'next_cursor',
            'cursor', 'batches', 'indexed_training_rows', 'total_training_rows', 'excluded_training_rows',
            'completed_sources', 'completed_batches', 'remaining_sources', 'partial_sources',
            'task_count', 'seconds_since_consumption', 'hunger_level', 'fatigue', 'attempt',
            'journal_count', 'model_calls', 'benchmarks', 'raw_removed_bytes', 'rows',
            'pid_start', 'pool_cap', 'cpu_permitted', 'model_permitted', 'chat_state', 'observed_at', 'port',
            'phase', 'operation')
        boolean = ('completed', 'ingested', 'normalized', 'completed_batch', 'source_exhausted',
            'source_fully_consumed', 'holdout_indexed', 'trained', 'serving_update', 'weight_changes',
            'native_accepted', 'accepted', 'effect_resolved', 'safe_to_resume', 'consumer_connected',
            'actionable_higher_priority', 'corpus_is_not_model_training', 'permission_change',
            'raw_removed', 'raw_absent_after', 'stopped_before_next_row', 'ok', 'alive', 'ready',
            'fresh', 'resources_ok', 'chat_busy', 'draw_busy', 'draining', 'coverage_complete',
            'stop_active', 'active', 'drained')
        hashes = ('source_sha256', 'config_sha256', 'data_contract_sha256', 'task_revision', 'revision',
            'maintenance_policy_sha256', 'policy_sha256', 'request_sha256', 'maintenance_request_sha256',
            'previous_sha256', 'maintenance_receipt_sha256', 'receipt_sha256', 's03_manifest_sha256',
            'before_revision', 'after_revision', 'normalized_sha256', 'python_binding_sha256')
        for name in numeric:
            if number(value.get(name)):
                out[name] = value[name]
        for name in boolean:
            if type(value.get(name)) is bool:
                out[name] = value[name]
        for name in hashes:
            if type(value.get(name)) is str and re.fullmatch(r'[0-9a-f]{64}', value[name]):
                out[name] = value[name]
        for name in ('schema', 'status', 'state', 'phase', 'stage', 'generation'):
            if type(value.get(name)) is str and re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', value[name]):
                out[name] = value[name]
        if 'task_id' in value:
            out['expected_task_matches'] = value['task_id'] == task
            if value['task_id'] == task:
                out['task_id'] = task
        reason = value.get('reason')
        if type(reason) is str:
            out['reason_sha256'] = hashlib.sha256(reason.encode()).hexdigest()
            if re.fullmatch(r'[A-Za-z0-9_.:-]{1,100}', reason):
                out['reason_category'] = reason
        return out

    def ticks(pid):
        if type(pid) is not int or pid < 2:
            return None
        try:
            row = Path('/proc', str(pid), 'stat').read_text().rsplit(')', 1)[1].split()
            return None if row[0] in ('Z', 'X') else int(row[19])
        except (FileNotFoundError, ProcessLookupError):
            return None

    installed_pins = {'/workspace/nox/agent/nox_ops/idlefeeding_coordinator_v7.py': '2134bcb78b39fb9822e12a090d2a5787de4b72fe0f28bce3d8df956f3b1af593', '/workspace/nox/agent/nox_ops/idlefeeding_recovery15.py': '2a13babd1e2727187c275393bb4709e4aedb6ac37dba3938df562983550a2bbb', '/workspace/nox/ops/nox_manager/nox_manager_loop.py': 'a8c8d64d1fe6ff71a0ed5d8c6f69076ae78364169ed1ef8ecf460eed6255c94a', '/workspace/nox/agent/nox_ops/idlefeeding_v7.py': 'c736a566352c7bbbc13ecb61cd04544108fc79c4e71f75cc3e827796df0bd9ac', '/workspace/nox/agent/nox_ops/idlefeeding_consumer_v7.py': '9cbd4166c052400b04bf8e2c571574fe8f9ceb62ea9e40fdc66af7b00d19b398', '/workspace/nox/agent/nox_ops/subagents/feed_v7.py': '284413212a6fc263bcfe6129236d6214a5db51d4b3bbbdc7f223de9ea1fc0415', '/workspace/nox/agent/nox_ops/subagents/maintenance_guard.py': '253ffff0caa52a82fea4725ad24007b9e4f4f08f4edf579661346ccadc48d2ed', '/workspace/nox/config/managed_fast_backends.v1.json': '1adcdef20acfc97f09357dfd895136b11a17abf9ceea6cd2b7a5c54db7b2a3eb', '/workspace/nox/agent/nox_ops/idlefeeding_support/recover.py': '32eb90992d187f9c33353b5b9cc4e4662d94c28b925583b1919fc05d42b4dccd', '/workspace/nox/agent/nox_ops/subagents/feed_ingress_v8.py': 'efd8657231ba2ebc4585636f014e16fb96d56ca9bc2938c0c5779b6998183311', '/workspace/nox/config/idlefeeding.v7.json': 'ac8866c11aa2349fd582267a0fd43bebe589b6934428e9f638cae5a121022546', '/workspace/nox/config/feed_recovery20261215.v1.json': '74ca33780697b10f33a42c0bd61e96ed77a5b7f404d3ed67586f62f7d8bec24f', '/workspace/nox/state/core/chat_presence.coverage.json': '3192bb228ae8b7794a7d3155cdaeead445937217437d5673f64493e63f9bb797', '/workspace/nox/state/ops/recovery-startup-20261214/boot/BOOT_RESUME_K1.py': '6f3131efdf3f1cf11f59b5da1f32a86cc1edbe85191ffc2de77891396a66f5ea', '/etc/vast_boot.d/00-00-nox-boot-resume.sh': '665a837ab90a51b13dd1b6775b8296fb1c36cd115d39ef25ae7811108c20c8fd', '/workspace/nox/state/task_admin/idlefeeding_v7/coordinator_python.v9.json': '661b559f8d11922162ff9c5a2f50d35ca9efa2766ce1da7b04d69a406e955954'}

    def fixed_snapshot(path, cap, tail=False):
        """Read only a fixed technical path; no imports, interpretation or writes."""
        remaining(1)
        parent = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        fd = None
        try:
            for part in path.parts[1:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
                os.close(parent)
                parent = child
                need(not os.fstat(parent).st_mode & 0o002, 'WORLD_WRITABLE_PARENT')
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent)
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1
                 and not before.st_mode & 0o002 and (tail or before.st_size <= cap), 'UNSAFE_TECHNICAL_FILE')
            offset = max(0, before.st_size - cap) if tail else 0
            os.lseek(fd, offset, os.SEEK_SET)
            raw = bytearray()
            wanted = min(before.st_size, cap)
            while len(raw) < wanted:
                remaining(1)
                chunk = os.read(fd, min(65536, wanted - len(raw)))
                if not chunk: break
                raw.extend(chunk)
            after = os.fstat(fd)
            current = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            identity = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
            unchanged = identity(before) == identity(after) == identity(current) and len(raw) == wanted
            if not tail: need(unchanged, 'TECHNICAL_FILE_CHANGED')
            return bytes(raw), before, unchanged
        finally:
            if fd is not None: os.close(fd)
            os.close(parent)

    def extra_observations():
        result['installed_files'] = []
        for path, expected in installed_pins.items():
            row = dict(path=path, expected_sha256=expected, status='UNAVAILABLE')
            result['installed_files'].append(row)
            try:
                raw, info, same = fixed_snapshot(Path(path), 1048576)
                actual = hashlib.sha256(raw).hexdigest()
                row.update(status='MATCH' if actual == expected else 'MISMATCH', bytes=len(raw), sha256=actual)
            except FileNotFoundError:
                row['status'] = 'ABSENT'
            except Exception as exc:
                row['error_category'] = type(exc).__name__
        result['installed_file_count'] = len(installed_pins)
        result['installed_file_matches'] = sum(row['status'] == 'MATCH' for row in result['installed_files'])
        selected = dict(status='UNAVAILABLE', expected_task_id=task, observational_only=True,
                        owner_phase66_completion_verified=False, whole_source_completion_asserted=False)
        result['selected_task'] = selected
        try:
            raw, info, same = fixed_snapshot(root / 'state/task_admin/registry.json', 64 << 20)
            result['registry_file_read'] = True
            registry = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
            need(type(registry) is dict, 'REGISTRY_OBJECT')
            value = registry.get(task)
            need(type(value) is dict and value.get('id') == task, 'SELECTED_TASK_MISSING')
            lease = value.get('_swarm') or {}
            spec = value.get('job_spec') or {}
            selected.update(status='OBSERVED', registry_bytes=len(raw), registry_sha256=hashlib.sha256(raw).hexdigest(),
                registry_mtime_ns=info.st_mtime_ns, registry_stable_during_read=same,
                task=fields(value), lease=fields(lease), job_spec=fields(spec),
                handler_matches=spec.get('handler') == 'native_feed', operation_matches=spec.get('operation') == 4601)
            after = os.stat(root / 'state/task_admin/registry.json', follow_symlinks=False)
            selected['registry_path_same_after_parse'] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
            selected['task_revision_matches_release'] = lease.get('revision') == revision
            selected['task_config_matches_release'] = spec.get('config_sha256') == config
            selected['task_policy_matches_release'] = spec.get('maintenance_policy_sha256') == policy
            selected['phase66_observed'] = lease.get('phase') == 66 and value.get('status') == 'done'
            operation = value.get('operation_receipt') or {}
            if type(operation) is dict:
                selected['operation_receipt'] = fields(operation)
                if type(operation.get('sha256')) is str and re.fullmatch(r'[0-9a-f]{64}', operation['sha256']):
                    selected['operation_receipt']['sha256'] = operation['sha256']
            for key in ('_feed_recovery_20261215', '_feed_source_binding_20261212', '_feed_source_binding_gate_20261212'):
                if type(value.get(key)) is dict:
                    selected[key] = fields(value[key])
            # Raw registry/other tasks are never returned. A phase value is only an
            # observation; no effect receipt or S03 data is replayed or inferred.
            del registry, value, raw
        except Exception as exc:
            selected['error_category'] = str(exc) if isinstance(exc, ValueError) and re.fullmatch(r'[A-Z0-9_]{1,80}', str(exc)) else type(exc).__name__
        log = dict(path=str(root / 'state/task_admin/service.log'), status='UNAVAILABLE', raw_tail_returned=False)
        result['owner_log'] = log
        try:
            raw, info, same = fixed_snapshot(root / 'state/task_admin/service.log', 65536, tail=True)
            text = raw.decode('utf-8', 'replace')
            exceptions = re.findall(r'^([A-Za-z][A-Za-z0-9_]*(?:Error|Exception)|Rejected|Hold):', text, re.M)
            frames = re.findall(r'File "/workspace/nox/agent/nox_ops/([A-Za-z0-9_/]+[.]py)", line ([0-9]+), in ([A-Za-z0-9_<>]+)', text)
            reasons = re.findall(r'^(?:ValueError|RuntimeError|Rejected|Hold): ((?:feed_|owner_|source_|recovery_)[A-Za-z0-9_]{1,100})$', text, re.M)
            log.update(status='OBSERVED', total_bytes=info.st_size, tail_bytes=len(raw),
                tail_sha256=hashlib.sha256(raw).hexdigest(), stable_during_read=same,
                exception_classes=exceptions[-24:], technical_reasons=reasons[-24:],
                code_frames=[dict(module=x, line=int(y), function=z) for x, y, z in frames[-24:]])
        except FileNotFoundError:
            log['status'] = 'ABSENT'
        except Exception as exc:
            log['error_category'] = type(exc).__name__

    targets = (
        ('config', root / 'config/idlefeeding.v7.json', 65536),
        ('status', state / 'status.json', 131072),
        ('consumer', state / 'consumer.json', 16384),
        ('request', state / 'maintenance_request.json', 65536),
        ('launch', state / 'launch.json', 16384),
        ('hold', state / 'maintenance_hold.json', 65536),
        ('source_cursor', state / 'source_cursor.json', 65536),
        ('latest', root / 'state/ops/idlefeeding07/latest.json', 262144),
        ('completed', state / 'completed' / (source + '.0.json'), 65536),
        ('migration', state / 'recovery20261215' / policy / 'receipt.json', 65536),
        ('migration_predecessor', state / 'recovery20261215' / policy / 'predecessor.evidence.json', 65536))
    targets += (
        ('owner_fence', root / 'state/task_admin/owner.fence.json', 16384),
        ('presence', root / 'state/core/chat_presence.json', 262144),
        ('fast_state', root / 'state/nox_manager/fast_backends.v1.json', 262144))
    try:
        need(os.getuid() == os.geteuid() == 0 and socket.gethostname() == '196be165daab', 'TARGET_IDENTITY')
        need(Path('/proc/sys/kernel/random/boot_id').read_text().strip() == expected_boot_id, 'TARGET_BOOT')
        result['owner'] = owner_status_aggregate(expected_boot_id)
        result['owner_rpc_count'] = result['owner'].get('rpc_count', 0)
        result['rpc_send_attempted'] = result['owner'].get('rpc_send_attempted') is True
        result['effects_unknown'] = result['owner'].get('effects_unknown') is True
        for label, path, cap in targets:
            row = dict(path=str(path), status='UNAVAILABLE')
            result['files'][label] = row
            try:
                raw, info = stable(path, cap)
                value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
                need(type(value) is dict, 'TECHNICAL_OBJECT_REQUIRED')
                documents[label] = value
                row.update(status='OBSERVED', bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                           mtime_ns=info.st_mtime_ns, values=fields(value))
                if label == 'config':
                    row['matches_expected_release'] = row['sha256'] == config
                for nested in ('metrics', 'feed', 'operational_recovery'):
                    if type(value.get(nested)) is dict:
                        row[nested] = fields(value[nested])
                if label in ('resources', 'presence'):
                    producer = value.get('producer') if label == 'resources' else value
                    row['producer'] = fields(producer)
                    if type(producer) is dict:
                        row['producer_alive_same_start_ticks'] = (type(producer.get('start_ticks')) is int
                            and ticks(producer.get('pid')) == producer.get('start_ticks'))
                    row['snapshot_age_seconds'] = time.time() - value['ts'] if number(value.get('ts')) else None
                    reasons = value.get('coverage_reasons')
                    if type(reasons) is list:
                        row['coverage_reasons'] = [reason for reason in reasons[:32] if type(reason) is str
                            and re.fullmatch(r'[A-Za-z0-9_.:/-]{1,180}', reason)]
                if label == 'fast_state':
                    row['manager'] = fields(value.get('manager'))
                    for group in ('children', 'roles', 'backends'):
                        if type(value.get(group)) is dict:
                            row[group] = {role: fields(value[group][role]) for role in ('S', 'A1', 'A2')
                                if type(value[group].get(role)) is dict}
                if label == 'source_cursor':
                    sources = value.get('sources')
                    need(type(sources) is list and len(sources) <= 128, 'CURSOR_SOURCE_BOUND')
                    selected = [item for item in sources if type(item) is dict and item.get('source_sha256') == source]
                    need(len(selected) <= 1, 'AMBIGUOUS_SOURCE_CURSOR')
                    row['selected_source'] = fields(selected[0].get('progress')) if selected else {}
                    row['selected_source_present'] = bool(selected)
                if label in ('consumer', 'launch'):
                    pid, start = value.get('pid'), value.get('start_ticks')
                    row['alive_same_start_ticks'] = type(start) is int and ticks(pid) == start
                    if label == 'consumer':
                        parent, start = value.get('parent_pid'), value.get('parent_start_ticks')
                        row['parent_alive_same_start_ticks'] = type(start) is int and ticks(parent) == start
                        row['heartbeat_age_seconds'] = max(0, time.time() - value['ts']) if number(value.get('ts')) else None
                if label == 'request':
                    task_value = value.get('task') or {}
                    if type(task_value) is dict:
                        row['task_status'] = task_value.get('status') if task_value.get('status') in (
                            'paused', 'open', 'queued', 'retry_wait', 'running', 'review', 'done',
                            'needs_advisor', 'blocked', 'unknown_effect') else 'OTHER'
                        row['task_id_matches'] = task_value.get('id') == task
                        row['task_source_cursor'] = fields(task_value.get('job_spec')).get('source_cursor')
            except FileNotFoundError:
                row['status'] = 'ABSENT'
            except Exception as exc:
                row.update(status='INPUT_UNAVAILABLE', error_category=str(exc) if isinstance(exc, ValueError)
                    and re.fullmatch(r'[A-Z0-9_]{1,80}', str(exc)) else type(exc).__name__)
        extra_observations()
        complete = documents.get('completed') or {}
        bound = (complete.get('schema') == 'nox.feed.completed.v7' and complete.get('task_id') == task
            and complete.get('source_sha256') == source and complete.get('config_sha256') == config
            and complete.get('task_revision') == revision and complete.get('maintenance_policy_sha256') == policy)
        result['progress'] = dict(completed_receipt_present='completed' in documents,
            completed_receipt_bound_to_release=bound,
            completed_marker=bound and complete.get('completed') is True,
            cursor_advanced=bound and type(complete.get('next_cursor')) is int and complete['next_cursor'] > 0,
            indexed_training_rows=complete.get('indexed_training_rows') if bound and number(complete.get('indexed_training_rows')) else None,
            owner_registry_task_status_read=result['registry_file_read'], s03_readback_reexecuted=False,
            whole_source_completion_asserted=False, owner_phase66_completion_verified=False,
            source_fully_consumed_native_flag=(complete.get('source_fully_consumed') if bound else None))
        cli = Path('/usr/local/bin/supervisorctl')
        raw, _ = stable(cli, 32768, observed_cli=True)
        need(hashlib.sha256(raw).hexdigest() == 'e8ffed288e3e5b627ece3cd753e1f7d49e186e5a8b4787733bb2902f164ae95e', 'SUPERVISORCTL_PIN_CHANGED')
        sup_config = Path('/etc/supervisor/supervisord.conf')
        config_raw, _ = stable(sup_config, 65536)
        need(hashlib.sha256(config_raw).hexdigest() == 'fcead12b4dcb7f56b31d223f1cfa89792bd6e8008f78708a831b41fab9ece25d', 'SUPERVISOR_CONFIG_PIN_CHANGED')
        observed = subprocess.run([str(cli), '-c', str(sup_config), 'status'], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=remaining(5), env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
        need(len(observed.stdout) <= 65536 and len(observed.stderr) <= 65536, 'SUPERVISOR_OUTPUT_BOUND')
        names = ('nox_task_admin', 'nox_control_poll', 'nox_subagents_scaler', 'nox_model_manager',
                 'nox_cascade_draft_recovery', 'nox_bge_m3_embed', 'nox_mem', 'nox_web_server')
        rows = {}
        for line in observed.stdout.decode('utf-8', 'replace').splitlines():
            match = re.fullmatch(r'([A-Za-z0-9_.-]{1,100})\s+(RUNNING|STOPPED|STOPPING|STARTING|FATAL|BACKOFF|EXITED|UNKNOWN)(.*)', line)
            if match and match[1] in names:
                item = dict(state=match[2], pid=None)
                pid = re.search(r'\bpid ([1-9][0-9]*)\b', match[3])
                if pid and match[2] == 'RUNNING':
                    item.update(pid=int(pid[1]), start_ticks=ticks(int(pid[1])))
                rows[match[1]] = item
        result['services'] = {name: rows.get(name, dict(state='NOT_RETURNED', pid=None)) for name in names}
        result['supervisor_exit_code'] = observed.returncode
        connection = None
        try:
            connection = http.client.HTTPConnection('127.0.0.1', 8091, timeout=remaining(5))
            connection.request('GET', '/v7/health', headers={'Connection': 'close'})
            response = connection.getresponse()
            raw = response.read(65537)
            need(len(raw) <= 65536, 'WEB_HEALTH_BOUND')
            value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
            need(type(value) is dict, 'WEB_HEALTH_OBJECT')
            result['web_health'] = dict(http_status=response.status, bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest(), values=fields(value))
            components = value.get('components')
            if type(components) is dict:
                result['web_health']['components'] = {name: fields(components[name])
                    for name in ('memory', 'graphics', 'research', 'push', 'legal', 'translation',
                                 'live', 'state', 'mood', 'companion') if type(components.get(name)) is dict}
        except Exception as exc:
            result['web_health'] = dict(status='UNAVAILABLE', error_category=type(exc).__name__)
        finally:
            if connection is not None:
                connection.close()
        result['file_bytes_read'] = consumed
        result['status'] = 'FEED_PROGRESS_SNAPSHOT_OBSERVED'
    except Exception as exc:
        result['status'] = 'PARTIAL' if result.get('rpc_send_attempted') or result['files'] else 'HOLD'
        result['error_category'] = str(exc) if isinstance(exc, ValueError) and re.fullmatch(r'[A-Z0-9_]{1,80}', str(exc)) else type(exc).__name__
    result['elapsed_ms'] = round((time.monotonic() - (deadline - 25)) * 1000)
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
    detail = dict(schema='nox.k1.feed_owner_reconcile.detail.v1',request_id=REQUEST_ID,
        expires_utc=EXPIRES_UTC,identity=live,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        helper_pins=HELPER_PINS,direct_file_mutations=False,deletions=0,
        owner_rpc_count=0,rpc_send_attempted=False,native_housekeeping_may_run=True,effects_unknown=False,
    model_requests_sent=0,service_actions_requested=False,
        full_nox_acceptance_verified=False)
    REPORT['effects_unknown'] = True
    observed = observe_feed_progress(expected_boot_id=live['boot_id'])
    check(type(observed) is dict and observed.get('schema') == 'nox.k1.feed_progress_observation.v1','OBSERVATION_SCHEMA')
    check(type(observed.get('owner_rpc_count')) is int and 0 <= observed['owner_rpc_count'] <= 1 and
          type(observed.get('rpc_send_attempted')) is bool and type(observed.get('effects_unknown')) is bool and
          observed.get('native_housekeeping_may_run') is True,'OWNER_STATUS_SCOPE')
    check(observed['owner_rpc_count'] == int(observed['rpc_send_attempted']),'OWNER_STATUS_COUNT')
    detail['core_status'] = observed
    for key in ('owner_rpc_count','rpc_send_attempted','effects_unknown'):
        REPORT[key] = detail[key] = observed[key]

    detail['identity_after'] = identity()
    detail['identity_stable'] = detail['identity_after'] == live
    detail['elapsed_seconds'] = round(time.monotonic()-started,3)
    raw = canonical(detail)
    check(len(raw) <= 3 * 1024**2, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(raw,6))
    REPORT.update(status='ENCRYPTED_FEED_OWNER_RECONCILE_READY',recipient_public_sha256=REPLY_SHA,
        envelope=envelope,envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 4 * 1024**2 - 1024, 'ENVELOPE_LIMIT')


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        REPORT.pop('envelope',None)
        REPORT.pop('envelope_sha256',None)
        REPORT.update(status='HOLD',reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)
    print('NOX_K1_FEED_OWNER_RECONCILE ' + canonical(REPORT).decode('ascii'),flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_FEED_OWNER_RECONCILE_READY' else 75)

NOX_FEED_OWNER_RECONCILE_PY
