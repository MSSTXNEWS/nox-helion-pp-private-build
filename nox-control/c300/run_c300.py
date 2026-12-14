#!/usr/bin/env python3
"""One expiring C300 read-only historical rootfs extraction; no retries, arbitrary commands or secret stdin."""
import base64, datetime, hashlib, json, os, re, secrets, shlex, subprocess, tempfile, time
import urllib.error, urllib.request
from pathlib import Path

INSTANCE, IP, PORT = 62038702, '211.245.212.130', 40257
HOST = '196be165daab'
REPO = 'MSSTXNEWS/nox-helion-pp-private-build'
SCRIPT = 'extract_rootfs.sh'
SCRIPT_SHA = 'acdd012fe061afa5f259e3bd220a3c864e78e7fcb04f342a99e51b185d91ce6c'
KNOWN_HOST = '[211.245.212.130]:40257 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOtw6fgnqEl5q4qxW0S4MOG5zvIfctUuCxxxmUsB+c0m'
DEADLINE = datetime.datetime.fromisoformat('2026-12-14T18:30:00+00:00').timestamp()
BASE = '/instances/%d/ssh/' % INSTANCE
REPORT = dict(schema='nox.c300.readonly-k1.v1', instance=INSTANCE, status='HOLD',
              ssh_attempted=False, attach_attempted=False, cleanup_absence_verified=False,
              host_key_trust='PINNED_PREVIOUS_READ_ONLY_OBSERVATION', native_workload_acceptance=False)

class Hold(Exception):
    pass

def require(ok, code):
    if not ok: raise Hold(code)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Hold('API_REDIRECT_REFUSED')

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
        code = error.code; error.close()
        raise Hold('API_HTTP_%d' % code) from None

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

def cleanup(public, bound_id):
    try:
        rows, complete = key_list(api('GET', BASE)); hits = own_matches(rows, public)
        require(len(hits) <= 1, 'CLEANUP_KEY_AMBIGUOUS')
        if not hits:
            require(complete and (bound_id is None or all(identifier(r['id']) != bound_id for r in rows)),
                    'CLEANUP_ABSENCE_UNPROVEN')
            REPORT['cleanup_absence_verified'] = True
            return
        require(bound_id is None or hits[0] == bound_id, 'CLEANUP_KEY_BINDING_CHANGED')
        REPORT['cleanup_delete_requested'] = True
        api('DELETE', BASE + hits[0])
        after, complete = key_list(api('GET', BASE))
        require(complete and not own_matches(after, public) and
                all(identifier(r['id']) != hits[0] for r in after), 'CLEANUP_ABSENCE_UNPROVEN')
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
    require(len(payload) == 21460 and hashlib.sha256(payload).hexdigest() == SCRIPT_SHA, 'READBACK_SOURCE_PIN')
    body = payload.decode('utf-8', 'strict')
    cipher_path = Path(__file__).resolve().parents[2] / 'control/artifacts/nox-core-swarm-serial59-20261211.encrypted.json'
    require(not cipher_path.is_symlink() and cipher_path.is_file(), 'HISTORICAL_INPUT_FILE_TYPE')
    with cipher_path.open('rb') as stream: ciphertext_input = stream.read(562640)
    require(len(ciphertext_input) == 562639 and hashlib.sha256(ciphertext_input).hexdigest() ==
            '8ba1dfacaf73b685c1cef8cb8feba6a5ede0246cc7a46e1286e08daa346573d2', 'HISTORICAL_INPUT_PIN')
    REPORT.update(source_commit=ref, run_id=run_id, run_attempt=attempt, expected_hostname=HOST)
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
        comment = 'nox-c300-k1-readonly-%s-%s-%s' % (run_id, attempt, secrets.token_hex(8))
        REPORT['temporary_key_comment'] = comment
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', comment, '-f', str(key)],
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=True)
        public = key.with_suffix('.pub').read_text().strip()
        require(public.split()[-1] == comment, 'LOCAL_PUBLIC_KEY_COMMENT')
        try:
            require(time.time() + 180 < DEADLINE, 'INSUFFICIENT_PROBE_TTL')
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
            argv = ['ssh', '-F', '/dev/null', '-T', '-i', str(key), '-p', str(PORT)]
            for option in options: argv += ['-o', option]
            argv += ['root@' + IP, 'bash -c ' + shlex.quote(body)]
            require(time.time() + 110 < DEADLINE, 'INSUFFICIENT_SSH_TTL')
            REPORT['ssh_attempted'] = True
            result = subprocess.run(argv, input=ciphertext_input, capture_output=True, timeout=100)
            REPORT.update(ssh_exit_code=result.returncode, stdout_sha256=hashlib.sha256(result.stdout).hexdigest(),
                          stderr_sha256=hashlib.sha256(result.stderr).hexdigest())
            stderr_patterns = ((b'Permission denied (publickey).', 'PUBLICKEY_DENIED'),
                (b'Host key verification failed', 'HOST_KEY_FAILURE'), (b'REMOTE HOST IDENTIFICATION HAS CHANGED', 'HOST_KEY_FAILURE'),
                (b'No ED25519 host key is known', 'HOST_KEY_FAILURE'), (b'Connection refused', 'CONNECTION_REFUSED'),
                (b'Connection timed out', 'TIMEOUT'), (b'Operation timed out', 'TIMEOUT'))
            REPORT['stderr_reason'] = next((reason for marker, reason in stderr_patterns if marker in result.stderr), 'UNKNOWN')
            require(len(result.stdout) <= 1024 * 1024 and len(result.stderr) <= 65536, 'SSH_OUTPUT_LIMIT')
            lines = result.stdout.decode('utf-8', 'strict').splitlines()
            marker = 'NOX_K1_ROOTFS_EXTRACTION '
            require(len(lines) == 1 and lines[0].startswith(marker), 'EXTRACTION_FRAME_UNCONFIRMED')
            value = json.loads(lines[0][len(marker):])
            base_fields = {'schema', 'status', 'request_id', 'identity', 'native_mutation_attempted',
                           'workload_acceptance_verified', 'archive_code_executed'}
            extra_fields = {'input_sha256', 'packed_sha256', 'target_count', 'selected_count', 'missing_count',
                            'archive_entry_count', 'recipient_public_sha256', 'envelope', 'envelope_sha256'}
            require(isinstance(value, dict) and set(value) <= base_fields | extra_fields | {'reason'} and
                    value.get('schema') == 'nox.k1.rootfs_extract.v1', 'EXTRACTION_SCHEMA_UNCONFIRMED')
            identity = value.get('identity')
            require(isinstance(identity, dict) and identity.get('hostname') == HOST and
                    type(identity.get('uid')) is int and identity['uid'] == 0 and
                    type(identity.get('euid')) is int and identity['euid'] == 0 and
                    identity.get('boot_id') == 'be476d3b-8d66-42ec-ad1f-d5316694f7c5' and
                    value.get('request_id') == 'nox-rootfs-extract-20261214T180000Z-01', 'EXTRACTION_IDENTITY')
            require(all(value.get(key) is False for key in ('native_mutation_attempted',
                    'workload_acceptance_verified', 'archive_code_executed')), 'EXTRACTION_READ_ONLY_SCOPE')
            if value.get('status') == 'HOLD':
                require(result.returncode == 75 and set(value) == base_fields | {'reason'} and
                        isinstance(value.get('reason'), str) and re.fullmatch(r'[A-Za-z0-9_]{1,128}', value['reason']),
                        'EXTRACTION_HOLD_BINDING')
                REPORT.update(status='READ_ONLY_EXTRACTION_HOLD', extraction=value)
            else:
                require(result.returncode == 0 and value.get('status') == 'ENCRYPTED_ROOTFS_EXTRACTION_READY' and
                        set(value) == base_fields | extra_fields, 'EXTRACTION_STATUS_EXIT_BINDING')
                require(value['input_sha256'] == '8ba1dfacaf73b685c1cef8cb8feba6a5ede0246cc7a46e1286e08daa346573d2' and
                        value['packed_sha256'] == '476a4ab009fc59b5b71f0230eed964f948f2efb27e51a85082c63447f58ba89f',
                        'EXTRACTION_INPUT_BINDING')
                require(all(type(value.get(k)) is int for k in ('target_count', 'selected_count', 'missing_count', 'archive_entry_count')) and
                        value['target_count'] == 37 and 0 <= value['selected_count'] <= 37 and
                        value['missing_count'] == 37 - value['selected_count'] and
                        1 <= value['archive_entry_count'] <= 256, 'EXTRACTION_COUNTS')
                envelope = value['envelope']
                require(isinstance(envelope, dict) and envelope.get('schema') == 'nox.aci.confidential-transport.v1' and
                        envelope.get('context') == 'NOX_CHANNEL_REPLY_V1:' + value['request_id'] and
                        envelope.get('recipient_public_sha256') == value['recipient_public_sha256'] ==
                        '843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21', 'EXTRACTION_RECIPIENT')
                require(hashlib.sha256(json.dumps(envelope, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()
                        == value.get('envelope_sha256'), 'EXTRACTION_ENVELOPE_HASH')
                REPORT.update(status='READ_ONLY_ENCRYPTED_ROOTFS_EXTRACTION_OBSERVED', observed_hostname=HOST, extraction=value)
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
    raise SystemExit(0 if REPORT['status'] == 'READ_ONLY_ENCRYPTED_ROOTFS_EXTRACTION_OBSERVED' else 75)
