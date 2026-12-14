#!/usr/bin/env python3
"""One fixed K1 observation; one SSH, one Owner status, conditional cleanup reconciliation."""
import base64, datetime, hashlib, json, os, re, secrets, shlex, subprocess, tempfile, time
import urllib.error, urllib.request
from pathlib import Path

INSTANCE, IP, PORT = 62038702, '211.245.212.130', 40257
HOST = '196be165daab'
REPO = 'MSSTXNEWS/nox-helion-pp-private-build'
SCRIPT = 'owner_exact18_readback.sh'
SCRIPT_SHA = 'c6749feb1eccda71b91f1ddc8bc5c364b00e72ee3c7fb948d2b510447886c55c'
KNOWN_HOST = '[211.245.212.130]:40257 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOtw6fgnqEl5q4qxW0S4MOG5zvIfctUuCxxxmUsB+c0m'
DEADLINE = datetime.datetime.fromisoformat('2026-12-14T19:15:00+00:00').timestamp()
BASE = '/instances/%d/ssh/' % INSTANCE
REPORT = dict(schema='nox.c300.k1-observation.v1', instance=INSTANCE, status='HOLD',
              ssh_attempted=False, attach_attempted=False, cleanup_absence_verified=False,
              host_key_trust='PINNED_PREVIOUS_READ_ONLY_OBSERVATION', native_workload_acceptance=False)

class Hold(Exception):
    pass

def require(ok, code):
    if not ok: raise Hold(code)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Hold('API_REDIRECT_REFUSED')


def identifier(value):
    require(type(value) in (str, int) and re.fullmatch(r'[1-9][0-9]{0,23}', str(value)), 'KEY_ID_FORMAT')
    return str(value)

def key_value(row):
    require(isinstance(row, dict), 'KEY_ROW_SCHEMA')
    values = [' '.join(row[k].split()[:2]) for k in ('ssh_key', 'key', 'public_key') if isinstance(row.get(k), str)]
    require(bool(values) and len(set(values)) == 1, 'KEY_VALUE_SCHEMA')
    require(len(values[0].split()) == 2, 'KEY_PUBLIC_IDENTITY_FORMAT')
    return values[0]

def key_list(value):
    meta = value if isinstance(value, dict) else {}
    require('success' not in meta or meta['success'] is True, 'KEY_LIST_API_FAILURE')
    names = [k for k in ('ssh_keys', 'keys') if k in meta]
    rows = value if isinstance(value, list) else meta.get(names[0]) if len(names) == 1 else None
    documented = meta.get('success') is True and isinstance(meta.get('ssh_keys'), str)
    if isinstance(rows, str): rows = json.loads(rows)
    REPORT['key_list_shape'] = {'container': type(value).__name__, 'known_fields': names,
                               'count': len(rows) if isinstance(rows, list) else None,
                               'documented_json_string': documented}
    require(isinstance(rows, list), 'KEY_LIST_SCHEMA')
    for row in rows: identifier(row.get('id') if isinstance(row, dict) else None); key_value(row)
    ids = [identifier(row['id']) for row in rows]
    require(len(ids) == len(set(ids)), 'DUPLICATE_KEY_IDS')
    paging = meta.get('pagination', {})
    require(isinstance(paging, dict), 'PAGINATION_SCHEMA')
    paging = {**meta, **paging}
    more = any(paging.get(k) not in (None, '', False, 0) for k in ('next', 'next_page', 'next_cursor', 'has_more'))
    total = next((paging[k] for k in ('total', 'total_count', 'count_total') if k in paging), None)
    offset = paging.get('offset', 0)
    numeric = type(total) in (str, int) and str(total).isdigit()
    # Vast's published schema is success=true plus ssh_keys as an unpaginated JSON string.
    pagination_fields = {'pagination', 'next', 'next_page', 'next_cursor', 'has_more', 'offset', 'limit', 'page', 'per_page'}
    unpaged = documented and not pagination_fields.intersection(meta)
    complete = not more and str(offset) == '0' and (int(total) == len(rows) if numeric else unpaged or not rows)
    REPORT['key_list_shape'].update(complete=complete, pagination_present=bool(meta.get('pagination')),
                                    has_more=more, total=int(total) if numeric else None)
    return rows, complete

def own_matches(rows, public):
    identity = ' '.join(public.split()[:2])
    return [identifier(row['id']) for row in rows if key_value(row) == identity]

def post_identifier(value):
    if not isinstance(value, dict): return None
    ids = [identifier(value[k]) for k in ('id', 'key_id', 'ssh_key_id') if value.get(k) is not None]
    require(not ids or len(set(ids)) == 1, 'POST_KEY_ID_AMBIGUOUS')
    return ids[0] if ids else None

def host_key(path):
    require(path.exists(), 'PINNED_HOST_KEY_MISSING')
    raw = path.read_bytes(); require(len(raw) <= 16384, 'HOST_KEY_FILE_LIMIT')
    lines = [line.split() for line in raw.decode('ascii').splitlines() if line and not line.startswith('#')]
    require(len(lines) == 1 and len(lines[0]) == 3, 'HOST_KEY_RECORD_FORMAT')
    host, kind, encoded = lines[0]
    require(host == '[%s]:%d' % (IP, PORT), 'HOST_KEY_ENDPOINT_BINDING')
    require(' '.join(lines[0]) == KNOWN_HOST, 'PINNED_HOST_KEY_CHANGED')
    key = base64.b64decode(encoded, validate=True)
    REPORT['ssh_host_key_known_hosts'] = ' '.join(lines[0])
    REPORT['ssh_host_key_sha256'] = 'SHA256:' + base64.b64encode(hashlib.sha256(key).digest()).decode().rstrip('=')


import email.utils

PREVIOUS_KEY_ID = '2434665'
PREVIOUS_KEY_COMMENT = 'nox-c300-k1-readonly-49364822974-1-7a0b9d7f251d8956'

class RateLimited(Hold):
    def __init__(self, retry_after):
        super().__init__('API_HTTP_429')
        self.retry_after = retry_after

def api(method, path, body=None):
    require(path.startswith('/instances/%d/' % INSTANCE), 'API_SCOPE')
    req = urllib.request.Request('https://console.vast.ai/api/v0' + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization': 'Bearer ' + os.environ['NOX2'],
                 'Accept': 'application/json', 'Content-Type': 'application/json'})
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=8) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
        require(len(raw) <= 4 * 1024 * 1024, 'API_RESPONSE_LIMIT')
        return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        code = error.code
        header = error.headers.get('Retry-After', '') if error.headers is not None else ''
        error.close()
        if code == 429:
            delay = None
            if re.fullmatch(r'[0-9]{1,10}', header.strip()):
                delay = float(header.strip())
            elif len(header) <= 128:
                try:
                    moment = email.utils.parsedate_to_datetime(header)
                    if moment.tzinfo is None:
                        moment = moment.replace(tzinfo=datetime.timezone.utc)
                    delay = max(0.0, moment.timestamp() - time.time())
                except (ValueError, TypeError, OverflowError):
                    pass
            raise RateLimited(delay) from None
        raise Hold('API_HTTP_%d' % code) from None

def rate_limit_wait(error, attempt, end, phase):
    delay = error.retry_after if error.retry_after is not None else (2, 4, 8, 8)[min(attempt, 3)]
    require(delay + 8 < end - time.monotonic(), 'RATE_LIMIT_EXCEEDS_CLEANUP_BUDGET')
    REPORT.setdefault('api_rate_limit_waits', []).append(
        {'phase': phase, 'seconds': round(delay, 3), 'retry_after_present': error.retry_after is not None})
    until = time.monotonic() + delay
    while True:
        remaining = until - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(10.0, remaining))

def key_snapshot(end, phase):
    for attempt in range(4):
        require(time.monotonic() + 8 < end, 'KEY_READ_BUDGET_EXHAUSTED')
        try:
            rows, complete = key_list(api('GET', BASE))
            require(complete, 'KEY_LIST_COMPLETENESS_UNPROVEN')
            return rows
        except RateLimited as error:
            if attempt == 3:
                raise Hold('KEY_READ_RATE_LIMIT_RETRY_LIMIT') from None
            rate_limit_wait(error, attempt, end, phase)
    raise Hold('KEY_READ_INCOMPLETE')

def exact_comment(row, expected):
    values = [row[k].strip() for k in ('name', 'comment') if isinstance(row.get(k), str)]
    for key in ('ssh_key', 'key', 'public_key'):
        value = row.get(key)
        if isinstance(value, str):
            parts = value.strip().split(None, 2)
            if len(parts) == 3:
                values.append(parts[2])
    return expected in values

def selected_key(rows, public, bound_id, expected_comment):
    if public is None:
        hits = [identifier(row['id']) for row in rows if identifier(row['id']) == bound_id]
    else:
        hits = own_matches(rows, public)
    require(len(hits) <= 1, 'CLEANUP_KEY_AMBIGUOUS')
    if not hits:
        require(bound_id is None or all(identifier(row['id']) != bound_id for row in rows),
                'CLEANUP_KEY_BINDING_CHANGED')
        return None
    require(bound_id is None or hits[0] == bound_id, 'CLEANUP_KEY_BINDING_CHANGED')
    row = next(row for row in rows if identifier(row['id']) == hits[0])
    if expected_comment is not None:
        require(exact_comment(row, expected_comment), 'PREVIOUS_KEY_COMMENT_MISMATCH')
    return hits[0]

def confirm_absence(public, bound_id, expected_comment, end, phase):
    for observation in range(3):
        rows = key_snapshot(end, phase)
        if selected_key(rows, public, bound_id, expected_comment) is None:
            return
        if observation < 2:
            require(time.monotonic() + 9 + observation < end, 'CLEANUP_CONFIRMATION_BUDGET')
            time.sleep(1 + observation)
    raise Hold('CLEANUP_ABSENCE_UNPROVEN')

def reconcile_key(public, bound_id, expected_comment, end, phase):
    for delete_attempt in range(3):
        rows = key_snapshot(end, phase)
        selected = selected_key(rows, public, bound_id, expected_comment)
        if selected is None:
            return
        REPORT[phase + '_delete_requested'] = True
        REPORT[phase + '_delete_requests'] = REPORT.get(phase + '_delete_requests', 0) + 1
        try:
            require(time.monotonic() + 8 < end, 'KEY_DELETE_BUDGET_EXHAUSTED')
            api('DELETE', BASE + selected)
        except RateLimited as error:
            if delete_attempt == 2:
                raise Hold('KEY_DELETE_RATE_LIMIT_RETRY_LIMIT') from None
            rate_limit_wait(error, delete_attempt, end, phase)
            continue  # A fresh complete GET and exact binding are required again.
        except Exception as error:
            REPORT[phase + '_delete_outcome_unconfirmed'] = True
            REPORT[phase + '_delete_error'] = str(error) if isinstance(error, Hold) else type(error).__name__
            # Never repeat a DELETE with an uncertain result. Only read its outcome.
            confirm_absence(public, selected, expected_comment, end, phase)
            return
        confirm_absence(public, selected, expected_comment, end, phase)
        return
    raise Hold('KEY_RECONCILIATION_INCOMPLETE')

def reconcile_previous_key():
    REPORT['previous_key_id'] = PREVIOUS_KEY_ID
    REPORT['previous_key_absence_verified'] = False
    try:
        reconcile_key(None, PREVIOUS_KEY_ID, PREVIOUS_KEY_COMMENT,
                      time.monotonic() + 90, 'previous_key')
        REPORT['previous_key_absence_verified'] = True
    except Exception as error:
        REPORT['previous_key_error'] = str(error) if isinstance(error, Hold) else type(error).__name__
        raise Hold('PREVIOUS_OWN_KEY_RECONCILIATION_REQUIRED') from None

def cleanup(public, bound_id):
    try:
        reconcile_key(public, bound_id, None, time.monotonic() + 75, 'cleanup')
        REPORT['cleanup_absence_verified'] = True
    except Exception as error:
        REPORT['cleanup_error'] = str(error) if isinstance(error, Hold) else type(error).__name__


def main():
    public = None; bound_id = None
    require(time.time() < DEADLINE, 'PROBE_EXPIRED')
    require(os.environ.get('C300') == SCRIPT and os.environ.get('GITHUB_REPOSITORY') == REPO, 'WORKFLOW_SCOPE')
    require(os.environ.get('C300_INST', str(INSTANCE)) == str(INSTANCE), 'INSTANCE_OVERRIDE_REFUSED')
    ref = os.environ.get('GITHUB_SHA', '')
    run_id = os.environ.get('GITHUB_RUN_ID', ''); attempt = os.environ.get('GITHUB_RUN_ATTEMPT', '')
    require(re.fullmatch(r'[0-9a-f]{40}', ref), 'FULL_GITHUB_SHA_REQUIRED')
    require(re.fullmatch(r'[0-9]{1,24}', run_id) and attempt == '1', 'RUN_ID_OR_ATTEMPT')
    require(bool(os.environ.get('NOX2')), 'VAST_CREDENTIAL_MISSING')
    payload_path = Path(__file__).resolve().with_name(SCRIPT)
    require(not payload_path.is_symlink(), 'READBACK_SOURCE_SYMLINK')
    payload = payload_path.read_bytes()
    require(len(payload) == 31800 and hashlib.sha256(payload).hexdigest() == SCRIPT_SHA, 'READBACK_SOURCE_PIN')
    body = payload.decode('utf-8', 'strict')
    REPORT.update(source_commit=ref, run_id=run_id, run_attempt=attempt, expected_hostname=HOST)
    reconcile_previous_key()  # First API operation: no new attach until exact prior absence.
    require(REPORT.get('previous_key_absence_verified') is True, 'PREVIOUS_OWN_KEY_NOT_CLEARED')
    instance = api('GET', '/instances/%d/' % INSTANCE)
    instance = instance.get('instances', instance) if isinstance(instance, dict) else instance
    if isinstance(instance, list):
        require(len(instance) == 1, 'INSTANCE_RESPONSE_AMBIGUOUS'); instance = instance[0]
    require(isinstance(instance, dict) and str(instance.get('id')) == str(INSTANCE), 'INSTANCE_IDENTITY')
    require(instance.get('public_ipaddr') == IP and instance.get('actual_status') == 'running', 'INSTANCE_ENDPOINT_OR_STATE')
    ports = instance.get('ports', {}).get('22/tcp', [])
    require(isinstance(ports, list) and ports and
            all(isinstance(p, dict) and str(p.get('HostPort')) == str(PORT) for p in ports), 'EXACT_SSH_PORT_REQUIRED')
    _, complete = key_list(api('GET', BASE))  # Parse before allocation; never print existing keys.
    require(complete, 'KEY_LIST_COMPLETENESS_UNPROVEN')
    REPORT['api_instance_verified'] = True
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix='nox-c300-') as directory:
        key = Path(directory) / 'identity'; known = Path(directory) / 'known_hosts'
        known.write_text(KNOWN_HOST + '\n', encoding='ascii'); known.chmod(0o600)
        host_key(known)
        comment = 'nox-c300-k1-observe-%s-%s-%s' % (run_id, attempt, secrets.token_hex(8))
        REPORT['temporary_key_comment'] = comment
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', comment, '-f', str(key)],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=True)
        public = key.with_suffix('.pub').read_text().strip()
        require(public.split()[-1] == comment, 'LOCAL_PUBLIC_KEY_COMMENT')
        REPORT['temporary_key_public_identity_sha256'] = hashlib.sha256(' '.join(public.split()[:2]).encode()).hexdigest()
        try:
            require(time.time() + 190 < DEADLINE, 'INSUFFICIENT_PROBE_TTL')
            REPORT['attach_attempted'] = True
            posted = api('POST', BASE, {'ssh_key': public})  # Never repeat an uncertain POST.
            posted_id = post_identifier(posted)
            time.sleep(45)  # One bounded propagation allowance, not an SSH retry.
            rows, _ = key_list(api('GET', BASE)); hits = own_matches(rows, public)
            require(len(hits) == 1 and (posted_id is None or posted_id == hits[0]), 'OWN_KEY_ID_UNPROVEN')
            bound_id = hits[0]; REPORT.update(temporary_key_id=bound_id, key_binding_verified=True)
            options = ['BatchMode=yes', 'IdentitiesOnly=yes', 'PreferredAuthentications=publickey',
                'PasswordAuthentication=no', 'KbdInteractiveAuthentication=no', 'StrictHostKeyChecking=yes',
                'UserKnownHostsFile=' + str(known), 'GlobalKnownHostsFile=/dev/null', 'KnownHostsCommand=none',
                'HashKnownHosts=no', 'UpdateHostKeys=no', 'VerifyHostKeyDNS=no', 'ProxyCommand=none', 'ProxyJump=none',
                'ForwardAgent=no', 'ClearAllForwardings=yes', 'PermitLocalCommand=no', 'ControlMaster=no',
                'ControlPath=none', 'ConnectionAttempts=1', 'ConnectTimeout=10', 'ServerAliveInterval=10',
                'ServerAliveCountMax=2', 'LogLevel=ERROR']
            argv = ['ssh', '-F', '/dev/null', '-T', '-n', '-i', str(key), '-p', str(PORT)]
            for option in options: argv += ['-o', option]
            argv += ['root@' + IP, 'bash -c ' + shlex.quote(body)]
            require(time.time() + 140 < DEADLINE, 'INSUFFICIENT_SSH_TTL')
            REPORT['ssh_attempted'] = True
            result = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=55)
            REPORT.update(ssh_exit_code=result.returncode, stdout_sha256=hashlib.sha256(result.stdout).hexdigest(),
                          stderr_sha256=hashlib.sha256(result.stderr).hexdigest())
            stderr_patterns = ((b'Permission denied (publickey).', 'PUBLICKEY_DENIED'),
                (b'Host key verification failed', 'HOST_KEY_FAILURE'), (b'REMOTE HOST IDENTIFICATION HAS CHANGED', 'HOST_KEY_FAILURE'),
                (b'No ED25519 host key is known', 'HOST_KEY_FAILURE'), (b'Connection refused', 'CONNECTION_REFUSED'),
                (b'Connection timed out', 'TIMEOUT'), (b'Operation timed out', 'TIMEOUT'))
            REPORT['stderr_reason'] = next((reason for marker, reason in stderr_patterns if marker in result.stderr), 'UNKNOWN')
            require(len(result.stdout) <= 4 * 1024 * 1024 and len(result.stderr) <= 65536, 'SSH_OUTPUT_LIMIT')
            lines = result.stdout.decode('utf-8', 'strict').splitlines()
            marker = 'NOX_K1_CLOSED_OBSERVATION '
            require(result.returncode == 0 and len(lines) == 1 and lines[0].startswith(marker), 'READBACK_FRAME_UNCONFIRMED')
            readback = json.loads(lines[0][len(marker):])
            allowed = set(['schema', 'status', 'request_id', 'identity', 'recipient_public_sha256', 'matched_file_count', 'returned_file_count', 'envelope', 'envelope_sha256', 'native_mutation_attempted', 'workload_acceptance_verified', 'native_housekeeping_may_run', 'owner_status_execution_requested', 'owner_rpc_attempted', 'owner_rpc_count', 'owner_effects_unknown', 'direct_file_mutations', 'task_claims_requested', 'leases_requested', 'registration_requested'])
            require(isinstance(readback, dict) and set(readback) == allowed and
                    readback.get('schema') == 'nox.k1.closed_observation.v1', 'READBACK_SCHEMA_UNCONFIRMED')
            identity = readback.get('identity')
            require(isinstance(identity, dict) and identity.get('hostname') == HOST and
                    type(identity.get('euid')) is int and identity['euid'] == 0 and
                    type(identity.get('uid')) is int and identity['uid'] == 0, 'READBACK_IDENTITY_UNCONFIRMED')
            envelope = readback.get('envelope')
            require(readback.get('status') == 'ENCRYPTED_OBSERVATION_READY' and
                    readback.get('request_id') == '60d8e422-869f-4a05-a0c8-19d5a0ab98c9' and
                    identity.get('boot_id') == 'be476d3b-8d66-42ec-ad1f-d5316694f7c5', 'READBACK_REQUEST_BINDING')
            require(isinstance(envelope, dict) and envelope.get('schema') == 'nox.aci.confidential-transport.v1' and
                    envelope.get('context') == 'NOX_CHANNEL_REPLY_V1:' + readback['request_id'] and
                    envelope.get('recipient_public_sha256') == readback.get('recipient_public_sha256') ==
                    '843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21', 'READBACK_RECIPIENT_BINDING')
            require(hashlib.sha256(json.dumps(envelope, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()
                    == readback.get('envelope_sha256'), 'READBACK_ENVELOPE_HASH')
            require(type(readback.get('matched_file_count')) is int and 0 <= readback['matched_file_count'] <= 18 and
                    type(readback.get('returned_file_count')) is int and 0 <= readback['returned_file_count'] <= readback['matched_file_count'], 'EXACT18_FILE_COUNTS')
            require(readback.get('native_housekeeping_may_run') is True and readback.get('owner_status_execution_requested') is True and
                    type(readback.get('native_mutation_attempted')) is bool and type(readback.get('owner_rpc_attempted')) is bool and
                    type(readback.get('owner_effects_unknown')) is bool and type(readback.get('owner_rpc_count')) is int and
                    0 <= readback['owner_rpc_count'] <= 1 and readback['native_mutation_attempted'] == readback['owner_rpc_attempted'] == (readback['owner_rpc_count'] == 1) and
                    all(readback.get(k) is False for k in ('direct_file_mutations', 'task_claims_requested', 'leases_requested', 'registration_requested', 'workload_acceptance_verified')), 'OBSERVATION_SCOPE_UNCONFIRMED')
            REPORT.update(status='ENCRYPTED_OBSERVATION_OBSERVED', observed_hostname=HOST,
                          readback={key: readback[key] for key in allowed})
        finally:
            try: host_key(known)
            except Exception as error: REPORT['host_key_record_error'] = str(error) if isinstance(error, Hold) else type(error).__name__
            if REPORT['attach_attempted']: cleanup(public, bound_id)

if __name__ == '__main__':
    try: main()
    except BaseException as error:
        REPORT.update(status='UNKNOWN' if REPORT['attach_attempted'] else 'HOLD',
                      reason=str(error) if isinstance(error, Hold) else type(error).__name__)
    if REPORT['attach_attempted'] and not REPORT['cleanup_absence_verified']:
        REPORT['status'] = 'CLEANUP_UNCONFIRMED'
    REPORT['observed_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    print('NOX_C300_RECEIPT ' + json.dumps(REPORT, sort_keys=True, ensure_ascii=True), flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_OBSERVATION_OBSERVED' else 75)
