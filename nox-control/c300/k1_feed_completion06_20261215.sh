#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_FEED_COMPLETION_PY'
"""One finite observation of the current native feed cycle and its natural restoration."""
import base64, datetime, hashlib, hmac, json, os, re, socket, subprocess, time, zlib
from pathlib import Path

REQUEST_ID = '735179bb-cd6e-44b0-b7f0-17b19161892f'
EXPIRES_UTC = '2026-12-15T04:15:00Z'
HELPER_PINS = {'core_status': 'f738151a4d4f3f8c463044b546c26d93fa60f62ae883a433b3f95516ea2e87ed'}
REPLY_SHA = '21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==',validate=True)
HOST = '196be165daab'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPORT = dict(schema='nox.k1.feed_completion_envelope.v1',status='HOLD',request_id=REQUEST_ID,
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
    deadline = time.monotonic() + 570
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
            'phase', 'operation', 'watchdog_pid', 'coordinator_deadline')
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
            revision_body={k:v for k,v in value.items() if k in ('id','job_spec','source_revision','revision','verify','code64','dependencies','deps','source','kind_hint')}
            actual_revision=hashlib.sha256(json.dumps(revision_body,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            selected['task_revision_matches_release'] = actual_revision == revision
            selected['computed_task_revision'] = actual_revision
            selected['worker_lease_revision_matches_release'] = lease.get('revision') == revision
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
            attempt=lease.get('attempt')
            if (selected['phase66_observed'] and actual_revision==revision and type(attempt) is int and attempt>0
                and selected['task_config_matches_release'] and selected['task_policy_matches_release']):
                receipt_name=hashlib.sha256(json.dumps([task,revision,attempt],sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()+'.json'
                receipt_path=state/'receipts'/receipt_name
                if operation.get('path')==str(receipt_path) and operation.get('completed') is True:
                    receipt_raw,_,_=fixed_snapshot(receipt_path,65536)
                    receipt=json.loads(receipt_raw.decode('utf-8'),object_pairs_hook=unique)
                    receipt_sha=hashlib.sha256(receipt_raw).hexdigest()
                    selected['worker_receipt']=dict(path=str(receipt_path),sha256=receipt_sha,bytes=len(receipt_raw),values=fields(receipt))
                    selected['owner_phase66_completion_verified']=bool(
                        selected['registry_path_same_after_parse'] and receipt_sha==operation.get('sha256')
                        and receipt.get('schema')=='nox.feed.receipt.v7' and receipt.get('task_id')==task
                        and receipt.get('revision')==revision and receipt.get('attempt')==attempt
                        and receipt.get('source_sha256')==source and receipt.get('config_sha256')==config
                        and receipt.get('maintenance_policy_sha256')==policy and receipt.get('completed') is True
                        and receipt.get('effect_resolved') is True and receipt.get('trained') is False)
            # Raw registry/other tasks are never returned. A phase value is only an
            # observation; no effect receipt or S03 data is replayed or inferred.
            del registry, value, raw
        except Exception as exc:
            selected['error_category'] = str(exc) if isinstance(exc, ValueError) and re.fullmatch(r'[A-Z0-9_]{1,80}', str(exc)) else type(exc).__name__
    request_digest='b80cfc60c586d39e353b74b796697bc59b231d38bba31cbe88fd5927a5e067b0'
    transaction_path=root/'state/ops/idlefeeding07'/(request_digest+'.json')
    record_path=root/'state/model_assets_v5/maintenance.json'

    def wait_existing_transaction():
        """Wait only for this existing receipt; never signal, renew or replay it."""
        until=min(time.monotonic()+360,deadline-190)
        observed=dict(request_sha256=request_digest,terminal_receipt_observed=False,
                      poll_limit_seconds=360,coordinator_actions_requested=False)
        result['maintenance_wait']=observed
        while True:
            remaining(1)
            need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==expected_boot_id,'TARGET_BOOT')
            try:
                raw,_,_=fixed_snapshot(transaction_path,262144)
                value=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
                need(value.get('schema')=='nox.feed.maintenance.receipt.v7' and value.get('request_sha256')==request_digest
                     and value.get('task_id')==task and value.get('source_sha256')==source
                     and value.get('maintenance_policy_sha256')==policy,'TRANSACTION_BINDING')
                observed.update(receipt_sha256=hashlib.sha256(raw).hexdigest(),values=fields(value))
                if number(value.get('started')):
                    observed['normal_alarm_estimate_epoch']=value['started']+540
                if value.get('status') in ('INDEXED_AND_RESUMED','PAUSED_AND_RESUMED','HOLD'):
                    observed['terminal_receipt_observed']=True
                    break
                watchdog=value.get('watchdog_pid')
                if type(watchdog) is int:
                    observed['watchdog']=dict(pid=watchdog,observed_start_ticks=ticks(watchdog),launch_incarnation_recorded=False)
            except Exception as exc:
                observed['receipt_error_category']=type(exc).__name__
            try:
                raw,_,_=fixed_snapshot(record_path,262144)
                record=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
                observed['maintenance_record']=dict(sha256=hashlib.sha256(raw).hexdigest(),values=fields(record),
                    exact_coordinator_source=record.get('wrapper_sha256')=='2134bcb78b39fb9822e12a090d2a5787de4b72fe0f28bce3d8df956f3b1af593',
                    alive_same_start_ticks=type(record.get('start_ticks')) is int and ticks(record.get('pid'))==record.get('start_ticks'))
            except FileNotFoundError:
                observed['maintenance_record']=dict(status='ABSENT')
            except Exception as exc:
                observed['record_error_category']=type(exc).__name__
            if time.monotonic()>=until:
                observed['observation_deadline_reached']=True
                break
            time.sleep(min(2,max(0,until-time.monotonic())))

    targets = (
        ('transaction', transaction_path, 262144),
        ('maintenance_record', record_path, 262144),
        ('integration', state / 'integration.json', 65536),
        ('s03_index', state / 'corpora' / source / 's03_index.000000.json', 262144),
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
        result['owner']={'status':'NOT_REQUESTED','rpc_count':0,'effects_unknown':False}
        wait_existing_transaction()
        result['runtime_models']=observe_runtime_models(
            managed_config_sha256='1adcdef20acfc97f09357dfd895136b11a17abf9ceea6cd2b7a5c54db7b2a3eb',
            managed_generation='k1-runtime-recovery-20261215-v2',
            manager_source_sha256='a8c8d64d1fe6ff71a0ed5d8c6f69076ae78364169ed1ef8ecf460eed6255c94a',
            deadline_monotonic=min(time.monotonic()+150,deadline-35))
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
                if label == 's03_index':
                    entries=value.get('entries')
                    if type(entries) is list and len(entries)<=512:
                        row['entry_count']=len(entries)
                        row['exact_readback_count']=sum(type(x) is dict and x.get('readback')=='EXACT' for x in entries)
                        row['holdout_false_count']=sum(type(x) is dict and x.get('holdout') is False for x in entries)
                if label == 'maintenance_record':
                    row['coordinator_alive_same_start_ticks']=type(value.get('start_ticks')) is int and ticks(value.get('pid'))==value.get('start_ticks')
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
        index=result['files'].get('s03_index') or {}
        index_value=documents.get('s03_index') or {}
        result['progress']['indexed_batch_receipt_verified']=bool(bound and complete.get('completed') is True
            and index.get('sha256')==complete.get('s03_manifest_sha256')
            and index_value.get('schema')=='nox.feed.s03.index.v7'
            and index_value.get('source_sha256')==source and index_value.get('config_sha256')==config
            and type(index.get('entry_count')) is int and index['entry_count']==complete.get('indexed_training_rows')
            and index['entry_count']==index.get('exact_readback_count')==index.get('holdout_false_count'))
        cli = Path('/usr/local/bin/supervisorctl')
        raw, _ = stable(cli, 32768, observed_cli=True)
        need(hashlib.sha256(raw).hexdigest() == 'e8ffed288e3e5b627ece3cd753e1f7d49e186e5a8b4787733bb2902f164ae95e', 'SUPERVISORCTL_PIN_CHANGED')
        sup_config = Path('/etc/supervisor/supervisord.conf')
        config_raw, _ = stable(sup_config, 65536)
        need(hashlib.sha256(config_raw).hexdigest() == 'fcead12b4dcb7f56b31d223f1cfa89792bd6e8008f78708a831b41fab9ece25d', 'SUPERVISOR_CONFIG_PIN_CHANGED')
        observed = subprocess.run([str(cli), '-c', str(sup_config), 'status'], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=remaining(5), env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C'})
        need(len(observed.stdout) <= 65536 and len(observed.stderr) <= 65536, 'SUPERVISOR_OUTPUT_BOUND')
        names = ('nox_task_admin','nox_control_poll','nox_subagents_scaler','nox_model_manager',
            'nox_cascade_draft_recovery','nox_bge_m3_embed','nox_mem','nox_rerank','nox_api_bridge',
            'nox_runtime_activity','nox_runtime_optimizer','nox_searxng','nox_web_chat_auth',
            'nox_web_chat_tunnel','nox_web_chat_url','nox_web_legal','nox_web_research','nox_web_server')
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
        result['services_observed_utc']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
        if (rows.get('nox_task_admin') or {}).get('state')=='RUNNING':
            remaining(7)
            result['owner']=owner_status_aggregate(expected_boot_id)
            result['owner_rpc_count']=result['owner'].get('rpc_count',0)
            result['rpc_send_attempted']=result['owner'].get('rpc_send_attempted') is True
            result['effects_unknown']=result['owner'].get('effects_unknown') is True
            extra_observations()
            result['progress']['owner_registry_task_status_read']=result['registry_file_read']
            result['progress']['owner_phase66_completion_verified']=(result.get('selected_task') or {}).get('owner_phase66_completion_verified') is True
        else:
            result['owner']={'status':'SKIPPED_OWNER_NOT_RUNNING','rpc_count':0,'effects_unknown':False}
        result['web_health']=(result.get('runtime_models') or {}).get('web_health',{})
        connection=None
        try:
            body=rows.get('nox_cascade_draft_recovery') or {}
            need(body.get('state')=='RUNNING' and type(body.get('pid')) is int,'BODY_NOT_RUNNING')
            raw,_,_=fixed_snapshot(Path('/etc/supervisor/conf.d/nox_cascade_draft_recovery.conf'),65536)
            need(hashlib.sha256(raw).hexdigest()=='19757b5e552b27b249604353791f58599b2e0c95a06ff4b4f09581e7813ca9a5','BODY_CONFIG_CHANGED')
            before_tick=ticks(body['pid']);sockets=set()
            for line in Path('/proc/net/tcp').read_text().splitlines()[1:]:
                row=line.split()
                if row[1]=='0100007F:%04X'%8104 and row[3]=='0A':sockets.add('socket:['+row[9]+']')
            owned=set()
            for entry in Path('/proc',str(body['pid']),'fd').iterdir():
                try:owned.add(os.readlink(entry))
                except OSError:pass
            need(sockets and sockets<=owned and before_tick==body['start_ticks'],'BODY_LISTENER_BINDING')
            connection=http.client.HTTPConnection('127.0.0.1',8104,timeout=remaining(3))
            connection.request('GET','/health',headers={'Connection':'close'})
            response=connection.getresponse();raw=response.read(65537)
            need(len(raw)<=65536 and ticks(body['pid'])==before_tick,'BODY_READ_BOUND_OR_CHANGED')
            value=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
            result['body_health']=dict(http_status=response.status,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                pid=body['pid'],start_ticks=before_tick,listener_bound=True,values=fields(value))
        except Exception as exc:
            result['body_health']=dict(status='UNAVAILABLE',error_category=str(exc) if isinstance(exc,ValueError)
                and re.fullmatch(r'[A-Z0-9_]{1,80}',str(exc)) else type(exc).__name__)
        finally:
            if connection is not None:connection.close()
        result['file_bytes_read'] = consumed
        result['status'] = 'FEED_PROGRESS_SNAPSHOT_OBSERVED'
    except Exception as exc:
        result['status'] = 'PARTIAL' if result.get('rpc_send_attempted') or result['files'] else 'HOLD'
        result['error_category'] = str(exc) if isinstance(exc, ValueError) and re.fullmatch(r'[A-Z0-9_]{1,80}', str(exc)) else type(exc).__name__
    result['elapsed_ms'] = round((time.monotonic() - (deadline - 570)) * 1000)
    return result


def observe_runtime_models(*, managed_config_sha256, managed_generation, manager_source_sha256, deadline_monotonic):
    """Bounded PID/listener/health observation. No POST, task, auth or model request."""
    import datetime, hashlib, http.client, json, os, re, stat, subprocess, time
    from pathlib import Path
    root = Path('/workspace/nox')
    ports = {'S': 8111, 'A1': 8112, 'A2': 8113}
    started = time.monotonic()
    report = dict(schema='nox.k1.runtime_model_observation.v1', fast={}, web_health={}, public_url=None,
                  model_requests_sent=0, direct_owner_rpc_count=0, service_actions_requested=False)
    class Hold(Exception): pass
    def need(value, reason):
        if not value:
            raise Hold(reason)

    def sha(raw):
        return hashlib.sha256(raw).hexdigest()

    def read(path, cap):
        path = Path(path)
        fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        target = None
        try:
            for name in path.parts[1:-1]:
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                os.close(fd)
                fd = child
            target = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
            before = os.fstat(target)
            need(stat.S_ISREG(before.st_mode) and before.st_size <= cap, 'READ_TYPE_SIZE')
            raw = bytearray()
            while len(raw) <= cap:
                block = os.read(target, min(65536, cap + 1 - len(raw)))
                if not block:
                    break
                raw.extend(block)
            identity = lambda value: (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)
            need(len(raw) == before.st_size and identity(os.fstat(target)) == identity(before) ==
                 identity(os.stat(path.name, dir_fd=fd, follow_symlinks=False)), 'READ_RACE')
            return bytes(raw)
        finally:
            if target is not None:
                os.close(target)
            os.close(fd)

    def process(pid):
        need(type(pid) is int and pid > 1, 'PROCESS_PID')
        fields = Path('/proc', str(pid), 'stat').read_text().rsplit(')', 1)[1].split()
        return dict(pid=pid, parent_pid=int(fields[1]), start_ticks=int(fields[19]))

    def listener(pid, port):
        inodes = set()
        for line in Path('/proc/net/tcp').read_text().splitlines()[1:]:
            fields = line.split()
            if fields[1] == '0100007F:%04X' % port and fields[3] == '0A':
                inodes.add('socket:[' + fields[9] + ']')
        owned = set()
        for entry in Path('/proc', str(pid), 'fd').iterdir():
            try:
                owned.add(os.readlink(entry))
            except OSError:
                pass
        return bool(inodes) and inodes <= owned

    def http_get(port, path, timeout, cap=65536):
        connection = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
        try:
            connection.request('GET', path, headers={'Connection': 'close'})
            response = connection.getresponse()
            raw = response.read(cap + 1)
            need(len(raw) <= cap, 'HTTP_READ_LIMIT')
            result = dict(http_status=response.status, response_bytes=len(raw), response_sha256=sha(raw))
            try:
                value = json.loads(raw)
                if isinstance(value, dict):
                    result.update({k: v for k, v in value.items() if k in ('ok', 'ready', 'alive') and type(v) is bool})
                    if value.get('status') in ('ok', 'READY', 'LIVE', 'HOLD', 'ERROR', 'loading model'):
                        result['status'] = value['status']
                    if isinstance(value.get('components'), dict):
                        result['components'] = {name: {k: v for k, v in item.items()
                            if (k == 'ready' and type(v) is bool) or (k == 'status' and v in ('LIVE', 'HOLD', 'ERROR', 'READY'))}
                            for name, item in value['components'].items() if name in
                            ('memory', 'graphics', 'research', 'push', 'legal', 'translation', 'live', 'state', 'mood', 'companion') and isinstance(item, dict)}
            except (ValueError, TypeError):
                pass
            return result
        finally:
            connection.close()

    def fast_state():
        value = json.loads(read(root / 'state/nox_manager/fast_backends.v1.json', 524288))
        need(value.get('schema') == 'nox.manager.fast-state.v1', 'FAST_SCHEMA')
        result = dict(status='OTHER', config_matches=value.get('config_sha256') == managed_config_sha256,
                      generation_matches=value.get('generation') == managed_generation, backends={}, ready=False)
        if value.get('status') in ('STARTING', 'READY', 'HOLD', 'STOPPED', 'YIELDED'):
            result['status'] = value['status']
        reason = value.get('reason')
        if isinstance(reason, str) and re.fullmatch(r'[A-Za-z0-9_.: -]{1,256}', reason):
            result['reason'] = reason
        if not (result['config_matches'] and result['generation_matches']):
            return result
        manager = value.get('manager') or {}
        incarnation = process(manager.get('pid'))
        need(incarnation['start_ticks'] == manager.get('start_ticks'), 'MANAGER_INCARCERATION')
        result['manager'] = incarnation
        if result['status'] != 'READY':
            return result
        rows = value.get('backends') or {}
        need(set(rows) == set(ports), 'FAST_THREE_ROLES')
        for role, port in ports.items():
            row = rows[role]
            live = process(row.get('pid'))
            bound = (live['start_ticks'] == row.get('start_ticks') and live['parent_pid'] == incarnation['pid'] and
                     row.get('port') == port and row.get('status') == 'READY' and listener(live['pid'], port))
            item = dict(**live, port=port, identity_bound=bound)
            if bound:
                try:
                    item['health'] = http_get(port, '/health', 1)
                    bound = (item['health']['http_status'] == 200 and item['health'].get('status') == 'ok' and
                             process(live['pid']) == live)
                except Exception as exc:
                    item['health'] = dict(error_type=type(exc).__name__)
                    bound = False
            item['ready'] = bound
            result['backends'][role] = item
        result['ready'] = all(row['ready'] for row in result['backends'].values())
        return result

    def tunnel_url():
        need(sha(read('/usr/local/bin/supervisorctl', 4096)) == 'e8ffed288e3e5b627ece3cd753e1f7d49e186e5a8b4787733bb2902f164ae95e', 'SUPERVISORCTL_SOURCE')
        run = subprocess.run(['/usr/local/bin/supervisorctl', '-c', '/etc/supervisor/supervisord.conf', 'status', 'nox_web_chat_tunnel'],
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=3)
        match = re.fullmatch(rb'nox_web_chat_tunnel\s+RUNNING\s+pid\s+([0-9]+),[^\r\n]*\r?\n?', run.stdout)
        need(run.returncode == 0 and match is not None, 'TUNNEL_NOT_RUNNING')
        live = process(int(match[1]))
        raw_url = read(root / 'agent/out/WEB_CHAT_TUNNEL_ORIGIN.txt', 512).decode('ascii').strip()
        need(re.fullmatch(r'https://[a-z0-9-]+\.trycloudflare\.com', raw_url) is not None, 'URL_FORMAT')
        path = root / 'agent/out/web_chat_tunnel.log'
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            need(stat.S_ISREG(info.st_mode), 'TUNNEL_LOG_TYPE')
            os.lseek(fd, max(0, info.st_size - 65536), os.SEEK_SET)
            tail = os.read(fd, 65536).decode('utf-8', 'replace')
        finally:
            os.close(fd)
        marks = list(re.finditer(r'----- start ([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}Z) -----', tail))
        need(bool(marks), 'CURRENT_TUNNEL_MARKER_UNAVAILABLE')
        marker = marks[-1]
        epoch = datetime.datetime.strptime(marker[1], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=datetime.timezone.utc).timestamp()
        boot = next(int(line.split()[1]) for line in Path('/proc/stat').read_text().splitlines() if line.startswith('btime '))
        start = boot + live['start_ticks'] / os.sysconf('SC_CLK_TCK')
        urls = re.findall(r'https://[a-z0-9-]+\.trycloudflare\.com', tail[marker.end():])
        need(abs(start - epoch) <= 10 and urls and urls[-1] == raw_url and process(live['pid']) == live, 'CURRENT_TUNNEL_URL_BINDING')
        return raw_url

    try:
        need(re.fullmatch(r'[0-9a-f]{64}', managed_config_sha256) is not None and
             re.fullmatch(r'[0-9a-f]{64}', manager_source_sha256) is not None, 'EXPECTED_PIN_SHAPE')
        need(sha(read(root/'config/managed_fast_backends.v1.json',65536))==managed_config_sha256 and
             sha(read(root/'ops/nox_manager/nox_manager_loop.py',262144))==manager_source_sha256,
             'FAST_SOURCE_BINDING')
        wait_until=min(time.monotonic()+180,deadline_monotonic)
        stops=[Path('/run/nox/STOP')]+[root/p for p in ('STOP','STOP_ALL','state/STOP','state/STOP_ALL',
            'state/NOX_STOP','state/owner_stop.active','state/task_admin.off','state/nox_subagents.off','state/agents.off')]
        while True:
            need(not any(os.path.lexists(p) for p in stops),'STOP_ACTIVE')
            try:
                report['fast']=fast_state()
                if report['fast'].get('config_matches') and report['fast'].get('generation_matches') and (
                    report['fast'].get('ready') or report['fast'].get('status') in ('HOLD','STOPPED','YIELDED')):
                    break
            except Exception as exc:
                report['fast']=dict(status='UNAVAILABLE',error_type=type(exc).__name__)
            if time.monotonic()>=wait_until:
                report['fast']['observation_wait_expired']=True
                break
            time.sleep(.5)
        try: report['web_health']=http_get(8091,'/v7/health',10)
        except Exception as exc: report['web_health']=dict(error_type=type(exc).__name__)
        try: report['public_url']=tunnel_url()
        except Exception as exc: report['public_url_unavailable']=str(exc) if isinstance(exc,Hold) else type(exc).__name__
    except Exception as exc:
        report['reason']=str(exc) if isinstance(exc,Hold) else type(exc).__name__
    report['elapsed_seconds']=round(time.monotonic()-started,3)
    return report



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
    detail = dict(schema='nox.k1.feed_completion.detail.v1',request_id=REQUEST_ID,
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
    check(time.monotonic() - started < 600, 'WRAPPER_TIME_BUDGET')
    raw = canonical(detail)
    check(len(raw) <= 3 * 1024**2, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(raw,6))
    check(time.monotonic() - started < 600, 'WRAPPER_TIME_BUDGET')
    REPORT.update(status='ENCRYPTED_FEED_COMPLETION_READY',recipient_public_sha256=REPLY_SHA,
        envelope=envelope,envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 4 * 1024**2 - 1024, 'ENVELOPE_LIMIT')


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        REPORT.pop('envelope',None)
        REPORT.pop('envelope_sha256',None)
        REPORT.update(status='HOLD',reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)
    print('NOX_K1_FEED_COMPLETION ' + canonical(REPORT).decode('ascii'),flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_FEED_COMPLETION_READY' else 75)

NOX_FEED_COMPLETION_PY
