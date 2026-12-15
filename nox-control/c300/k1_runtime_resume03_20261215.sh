#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B -c '"""Unsealed fixed installed-runtime continuation carrier. Exact private source and contract required before use."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, sys, time, zlib
from pathlib import Path

# Fixed request, ciphertext, source and public-recipient constants inserted by the local builder.
REQUEST_ID = '"'"'7b57a3ce-68d7-4a9a-bd61-a4cc134d944c'"'"'
EXPIRES_UTC = '"'"'2026-12-15T04:00:00Z'"'"'
INPUT_BYTES = 25430
INPUT_SHA = '"'"'d7ab1fdf12f4026faee6f489bb33618e84e7e796e6c7ee3ba0b28d3818bc5054'"'"'
PACKED_BYTES = 18343
PACKED_SHA = '"'"'033a1c9cee3885dc6d3993e148bdac8dec4f8d2cf5be139b8b0d0d88f341ffae'"'"'
SOURCE_BYTES = 55944
SOURCE_SHA = '"'"'87fe59a80e8db4fdb60190690a5e0493fa92e31a140a7d77ec67b47153857b15'"'"'
SERVER_PUBLIC_SHA = '"'"'9439b444f21e310b8659c0b34a3a17de9f7efd6e2783a283bbdc68a97ffdfa7c'"'"'
REPLY_SHA = '"'"'21243b35f76634f6a242bcae12cab052e372e954b8de2b8cbf503091e409291c'"'"'
RECEIPT_KEYS = {'"'"'before_services'"'"', '"'"'owner_migration_observed'"'"', '"'"'owner_effects_quiet'"'"', '"'"'actual_restart_verified'"'"', '"'"'owner_rpc_count'"'"', '"'"'native_mutation_attempted'"'"', '"'"'previous_request_id'"'"', '"'"'native_feed_completed_verified'"'"', '"'"'previous_postimages_verified'"'"', '"'"'drain_released'"'"', '"'"'after_services'"'"', '"'"'target_hostname_sha256'"'"', '"'"'previous_mutations_reconciled'"'"', '"'"'runtime_observation'"'"', '"'"'runtime_observation_requested'"'"', '"'"'boot_callback_changed'"'"', '"'"'source_sha256'"'"', '"'"'journal_created'"'"', '"'"'owner_rpc_unknown'"'"', '"'"'commands'"'"', '"'"'feed_observation'"'"', '"'"'native_feed_may_start'"'"', '"'"'owner_before'"'"', '"'"'resource_producer_observed'"'"', '"'"'owner_rpc_send_attempted'"'"', '"'"'mode'"'"', '"'"'effects_unknown'"'"', '"'"'code_acceptance_claimed'"'"', '"'"'independent_services_resumed'"'"', '"'"'model_requests_sent_by_installer'"'"', '"'"'source_files_written'"'"', '"'"'schema'"'"', '"'"'status'"'"', '"'"'drain_request_attempted'"'"', '"'"'drain_owned'"'"', '"'"'owner_native_housekeeping_may_run'"'"', '"'"'owner_restart_requested'"'"', '"'"'owner_after'"'"', '"'"'request_id'"'"', '"'"'boot_id_sha256'"'"', '"'"'bank_or_keys_created'"'"', '"'"'configuration_files_written'"'"', '"'"'poller_updated'"'"', '"'"'manager_started'"'"', '"'"'reason'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'registry_written_by_installer'"'"', '"'"'old_drain_observed'"'"', '"'"'scaler_started'"'"', '"'"'drain_release_attempted'"'"'}
REQUIRED_KEYS = {'"'"'before_services'"'"', '"'"'owner_migration_observed'"'"', '"'"'owner_effects_quiet'"'"', '"'"'actual_restart_verified'"'"', '"'"'owner_rpc_count'"'"', '"'"'native_mutation_attempted'"'"', '"'"'previous_request_id'"'"', '"'"'native_feed_completed_verified'"'"', '"'"'previous_postimages_verified'"'"', '"'"'drain_released'"'"', '"'"'after_services'"'"', '"'"'target_hostname_sha256'"'"', '"'"'previous_mutations_reconciled'"'"', '"'"'runtime_observation'"'"', '"'"'runtime_observation_requested'"'"', '"'"'boot_callback_changed'"'"', '"'"'source_sha256'"'"', '"'"'journal_created'"'"', '"'"'owner_rpc_unknown'"'"', '"'"'commands'"'"', '"'"'feed_observation'"'"', '"'"'native_feed_may_start'"'"', '"'"'owner_before'"'"', '"'"'resource_producer_observed'"'"', '"'"'owner_rpc_send_attempted'"'"', '"'"'mode'"'"', '"'"'effects_unknown'"'"', '"'"'code_acceptance_claimed'"'"', '"'"'independent_services_resumed'"'"', '"'"'model_requests_sent_by_installer'"'"', '"'"'source_files_written'"'"', '"'"'schema'"'"', '"'"'status'"'"', '"'"'drain_request_attempted'"'"', '"'"'drain_owned'"'"', '"'"'owner_native_housekeeping_may_run'"'"', '"'"'owner_restart_requested'"'"', '"'"'owner_after'"'"', '"'"'request_id'"'"', '"'"'boot_id_sha256'"'"', '"'"'bank_or_keys_created'"'"', '"'"'configuration_files_written'"'"', '"'"'poller_updated'"'"', '"'"'manager_started'"'"', '"'"'reason'"'"', '"'"'full_nox_acceptance_verified'"'"', '"'"'registry_written_by_installer'"'"', '"'"'old_drain_observed'"'"', '"'"'scaler_started'"'"', '"'"'drain_release_attempted'"'"'}
REPLY_PUBLIC = base64.b64decode('"'"'LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUE0MGdOaWZnYUZWSDZNenYzaWlWcwp4T1BQYTBuQW1mc3RJbkcxOFo3R2t6SFd1MUQyMFZraVRqL3NEUXpBZUhLRlYyclRsTk5QYXNXSkx5WWZXQzVlClNzVTFoRWpmWjdyWGNKd2MrZ0RuNW05K1Evb250UW82bE5HbWlHMEQyV1B4ajZueExDbWVxOGt6Wk1LcTBlRkoKOW5YS1RyUUc2NXdkNFQyaSsrQjUyeXZIa0ZSeWhGdlEyL0Nka2lUekZrMmJTVFZTeUFraXN4WUk3WGFZZEtLYgpZZkJqYXFmOTRnUENtSGdWZk1MaUFJT2NqUjc2OXhJSjVvMFFVWEJYbWVWSkQ4VFMzZHUwdGpkMmNHaVVRVHB1CkJjT3BpaHdEZ3pueC9uSTM5UHhCcnRmR3FoWUZwblBlMjVHSjY2aGZOSmlieHF2UmY3TGllZ28rcE13MFBZNE4KTy9sVTk5Tk5lK3pES2xHQ3RzNjQrdHFpd0dtUlBqaHhaL25YbFBHWXM4elpYVkpGMUxLOVJ4S2J3RlhYVUR6TgpnVkZRSGlmeTVsR2hBdUd3eUd4ZUtJcW8vZG92UXU3dmZPbC8vbnJhTzJacGF6Zm44Ty9pdTBwVG1BaHJmT3NvCmltQTRvL08zdVBGWnArZEZDMjlmYU1WZGhLeE1aa0RzQVVJVWhnK0lBSUIxQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=='"'"', validate=True)

CONTEXT = '"'"'NOX_CHANNEL_REPLY_V1:'"'"' + REQUEST_ID
HOST = '"'"'196be165daab'"'"'
BOOT = '"'"'be476d3b-8d66-42ec-ad1f-d5316694f7c5'"'"'
SERVER_KEY = '"'"'/workspace/nox/state/ops/aci-transport-20261210/k1-private.pem'"'"'
BASE = Path('"'"'/workspace/nox/state/ops/recovery-startup-20261214'"'"')
INCOMING = BASE / '"'"'incoming'"'"'
STAGING = INCOMING / REQUEST_ID
SOURCE = STAGING / '"'"'RESUME_INSTALLED_RUNTIME_PRIVATE.py'"'"'
REPORT = dict(schema='"'"'nox.k1.sealed_runtime_resume.v1'"'"', status='"'"'HOLD'"'"',
    request_id=REQUEST_ID, expires_utc=EXPIRES_UTC, source_sha256=SOURCE_SHA,
    identity={}, private_file_staged=False, private_execution_requested=False,
    native_receipt_status=None, native_mutation_attempted=False, effects_unknown=False,
    full_nox_acceptance_verified=False, owner_rpc_count=0, model_requests_sent=0)


class Hold(Exception):
    pass


def check(condition, reason):
    if not condition:
        raise Hold(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=('"'"','"'"', '"'"':'"'"'), ensure_ascii=True).encode()


def openssl(arguments, data=None, descriptors=()):
    run = subprocess.run(['"'"'/usr/bin/openssl'"'"', *arguments], input=data, capture_output=True,
        pass_fds=descriptors, timeout=15, env={'"'"'PATH'"'"': '"'"'/usr/bin:/bin'"'"', '"'"'LANG'"'"': '"'"'C'"'"', '"'"'LC_ALL'"'"': '"'"'C'"'"'})
    check(run.returncode == 0, '"'"'OPENSSL_OPERATION_FAILED'"'"')
    check(len(run.stdout) <= 4 * 1024 * 1024, '"'"'OPENSSL_OUTPUT_LIMIT'"'"')
    return run.stdout

def encode_envelope(raw):
    # Compatible with the existing nox.aci.confidential-transport.v1 format.
    check(0 < len(raw) <= 3 * 1024 * 1024 and sha(REPLY_PUBLIC) == REPLY_SHA, '"'"'REPLY_INPUT_OR_RECIPIENT'"'"')
    aes, iv, mac = os.urandom(32), os.urandom(16), os.urandom(32)
    public_fd = os.memfd_create('"'"'nox-reply-public'"'"', flags=os.MFD_CLOEXEC)
    try:
        check(os.write(public_fd, REPLY_PUBLIC) == len(REPLY_PUBLIC), '"'"'PUBLIC_KEY_MEMORY_WRITE'"'"')
        os.lseek(public_fd, 0, os.SEEK_SET)
        wrapped = openssl(['"'"'pkeyutl'"'"', '"'"'-encrypt'"'"', '"'"'-pubin'"'"', '"'"'-inkey'"'"', '"'"'/proc/self/fd/'"'"' + str(public_fd),
            '"'"'-pkeyopt'"'"', '"'"'rsa_padding_mode:oaep'"'"', '"'"'-pkeyopt'"'"', '"'"'rsa_oaep_md:sha256'"'"',
            '"'"'-pkeyopt'"'"', '"'"'rsa_mgf1_md:sha256'"'"'], aes + iv + mac, (public_fd,))
    finally: os.close(public_fd)
    ciphertext = openssl(['"'"'enc'"'"', '"'"'-aes-256-cbc'"'"', '"'"'-e'"'"', '"'"'-nosalt'"'"', '"'"'-K'"'"', aes.hex(), '"'"'-iv'"'"', iv.hex()], raw)
    result = {'"'"'schema'"'"': '"'"'nox.aci.confidential-transport.v1'"'"', '"'"'context'"'"': CONTEXT,
        '"'"'recipient_public_sha256'"'"': REPLY_SHA, '"'"'plaintext_sha256'"'"': sha(raw), '"'"'plaintext_bytes'"'"': len(raw),
        '"'"'encrypted_key_b64'"'"': base64.b64encode(wrapped).decode('"'"'ascii'"'"'),
        '"'"'ciphertext_b64'"'"': base64.b64encode(ciphertext).decode('"'"'ascii'"'"')}
    result['"'"'hmac_sha256'"'"'] = hmac.new(mac, canonical(result), hashlib.sha256).hexdigest()
    return result




def parent_fd(path, writable=False):
    parts = Path(path).parts
    check(parts[0] == '"'"'/'"'"' and '"'"'..'"'"' not in parts, '"'"'PATH'"'"')
    fd = os.open('"'"'/'"'"', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        for part in parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = child
            s = os.fstat(fd)
            if writable:
                check(s.st_uid == s.st_gid == 0 and not s.st_mode & 0o002, '"'"'STAGING_PARENT_AUTHORITY'"'"')
        return fd
    except BaseException:
        os.close(fd)
        raise


def read_fixed(path, cap):
    directory = parent_fd(path)
    fd = None
    try:
        fd = os.open(Path(path).name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK, dir_fd=directory)
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and not before.st_mode & 0o077 and before.st_size <= cap, '"'"'PRIVATE_FILE_AUTHORITY'"'"')
        raw = bytearray()
        while len(raw) <= cap:
            block = os.read(fd, min(65536, cap + 1 - len(raw)))
            if not block:
                break
            raw.extend(block)
        after = os.fstat(fd)
        fields = lambda x: (x.st_dev,x.st_ino,x.st_size,x.st_uid,x.st_gid,x.st_mode,x.st_mtime_ns,x.st_ctime_ns)
        check(fields(before) == fields(after) == fields(os.stat(Path(path).name, dir_fd=directory, follow_symlinks=False)) and len(raw) == before.st_size, '"'"'PRIVATE_READ_RACE'"'"')
        return bytes(raw)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(directory)


def decrypt_fixed(envelope):
    fields = {'"'"'schema'"'"','"'"'context'"'"','"'"'recipient_public_sha256'"'"','"'"'plaintext_sha256'"'"','"'"'plaintext_bytes'"'"',
        '"'"'encrypted_key_b64'"'"','"'"'ciphertext_b64'"'"','"'"'hmac_sha256'"'"'}
    check(type(envelope) is dict and set(envelope) == fields and envelope['"'"'schema'"'"'] == '"'"'nox.aci.confidential-transport.v1'"'"', '"'"'ENVELOPE_SCHEMA'"'"')
    check(envelope['"'"'context'"'"'] == '"'"'NOX_CHANNEL_REQUEST_V1:'"'"' + REQUEST_ID and envelope['"'"'recipient_public_sha256'"'"'] == SERVER_PUBLIC_SHA,
        '"'"'ENVELOPE_REQUEST_RECIPIENT'"'"')
    check(envelope['"'"'plaintext_bytes'"'"'] == PACKED_BYTES and envelope['"'"'plaintext_sha256'"'"'] == PACKED_SHA, '"'"'PACKED_BINDING'"'"')
    wrapped = base64.b64decode(envelope['"'"'encrypted_key_b64'"'"'], validate=True)
    ciphertext = base64.b64decode(envelope['"'"'ciphertext_b64'"'"'], validate=True)
    check(256 <= len(wrapped) <= 1024 and len(ciphertext) <= PACKED_BYTES + 16, '"'"'CIPHERTEXT_SIZE'"'"')
    directory = parent_fd(SERVER_KEY)
    fd = None
    try:
        fd = os.open(Path(SERVER_KEY).name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=directory)
        s = os.fstat(fd)
        check(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o077 and 0 < s.st_size <= 16384, '"'"'SERVER_KEY_METADATA'"'"')
        key_path = '"'"'/proc/self/fd/'"'"' + str(fd)
        public = openssl(['"'"'pkey'"'"', '"'"'-in'"'"', key_path, '"'"'-pubout'"'"'], descriptors=(fd,))
        check(sha(public) == SERVER_PUBLIC_SHA, '"'"'SERVER_PUBLIC_PIN'"'"')
        os.lseek(fd, 0, os.SEEK_SET)
        keys = openssl(['"'"'pkeyutl'"'"', '"'"'-decrypt'"'"', '"'"'-inkey'"'"', key_path,
            '"'"'-pkeyopt'"'"', '"'"'rsa_padding_mode:oaep'"'"', '"'"'-pkeyopt'"'"', '"'"'rsa_oaep_md:sha256'"'"',
            '"'"'-pkeyopt'"'"', '"'"'rsa_mgf1_md:sha256'"'"'], wrapped, (fd,))
    finally:
        if fd is not None:
            os.close(fd)
        os.close(directory)
    check(len(keys) == 80, '"'"'WRAPPED_KEY_LENGTH'"'"')
    body = {k:v for k,v in envelope.items() if k != '"'"'hmac_sha256'"'"'}
    check(type(envelope['"'"'hmac_sha256'"'"']) is str and hmac.compare_digest(
        hmac.new(keys[48:], canonical(body), hashlib.sha256).hexdigest(), envelope['"'"'hmac_sha256'"'"']), '"'"'ENVELOPE_AUTHENTICATION'"'"')
    packed = openssl(['"'"'enc'"'"','"'"'-aes-256-cbc'"'"','"'"'-d'"'"','"'"'-nosalt'"'"','"'"'-K'"'"',keys[:32].hex(),'"'"'-iv'"'"',keys[32:48].hex()], ciphertext)
    check(len(packed) == PACKED_BYTES and sha(packed) == PACKED_SHA, '"'"'DECRYPTED_PIN'"'"')
    decoder = zlib.decompressobj()
    raw = decoder.decompress(packed, SOURCE_BYTES + 1)
    check(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
        len(raw) == SOURCE_BYTES and sha(raw) == SOURCE_SHA, '"'"'PRIVATE_SOURCE_PIN'"'"')
    return raw


def stage(raw):
    parent = parent_fd(INCOMING, writable=True)
    try:
        try:
            os.mkdir(INCOMING.name, 0o700, dir_fd=parent)
            os.fsync(parent)
        except FileExistsError:
            pass
        fd = os.open(INCOMING.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
        try:
            info = os.fstat(fd)
            check(info.st_uid == info.st_gid == 0 and stat.S_IMODE(info.st_mode) == 0o700, '"'"'INCOMING_AUTHORITY'"'"')
            os.mkdir(REQUEST_ID, 0o700, dir_fd=fd)
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.close(parent)
    directory = parent_fd(SOURCE, writable=True)
    try:
        fd = os.open(SOURCE.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=directory)
        with os.fdopen(fd, '"'"'wb'"'"') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(directory)
        check(sha(read_fixed(SOURCE, SOURCE_BYTES)) == SOURCE_SHA, '"'"'SAVED_SOURCE_PIN'"'"')
    finally:
        os.close(directory)
    REPORT['"'"'private_file_staged'"'"'] = True


def main():
    live = dict(hostname=socket.gethostname(), uid=os.getuid(), euid=os.geteuid(),
        boot_id=Path('"'"'/proc/sys/kernel/random/boot_id'"'"').read_text().strip())
    REPORT['"'"'identity'"'"'] = live
    check(live == dict(hostname=HOST,uid=0,euid=0,boot_id=BOOT), '"'"'TARGET_BINDING'"'"')
    check(time.time() < datetime.datetime.fromisoformat(EXPIRES_UTC.replace('"'"'Z'"'"','"'"'+00:00'"'"')).timestamp(), '"'"'REQUEST_EXPIRED'"'"')
    raw = sys.stdin.buffer.read(INPUT_BYTES + 1)
    check(len(raw) == INPUT_BYTES and sha(raw) == INPUT_SHA, '"'"'FIXED_CIPHERTEXT_INPUT'"'"')
    source = decrypt_fixed(json.loads(raw))
    check(not os.path.lexists(BASE / '"'"'feed-recovery15'"'"' / REQUEST_ID), '"'"'REQUEST_ALREADY_CLAIMED'"'"')
    stage(source)
    REPORT['"'"'private_execution_requested'"'"'] = True
    child = subprocess.run([sys.executable, '"'"'-I'"'"', '"'"'-B'"'"', str(SOURCE), '"'"'--apply'"'"', '"'"'--request-id'"'"', REQUEST_ID,
        '"'"'--expected-source-sha256'"'"', SOURCE_SHA], stdin=subprocess.DEVNULL, capture_output=True, timeout=620,
        cwd='"'"'/'"'"', env={'"'"'PATH'"'"':'"'"'/usr/local/bin:/usr/bin:/bin'"'"','"'"'LANG'"'"':'"'"'C'"'"','"'"'LC_ALL'"'"':'"'"'C'"'"'})
    REPORT['"'"'child_exit_code'"'"'] = child.returncode
    check(len(child.stdout) <= 262144 and len(child.stderr) <= 65536, '"'"'CHILD_OUTPUT_LIMIT'"'"')
    lines = child.stdout.decode('"'"'utf-8'"'"','"'"'strict'"'"').splitlines()
    marker = '"'"'NOX_K1_INSTALLED_RUNTIME_RESUME '"'"'
    check(len(lines) == 1 and lines[0].startswith(marker), '"'"'CHILD_RECEIPT_FRAME'"'"')
    receipt = json.loads(lines[0][len(marker):])
    check(type(receipt) is dict and set(receipt) <= RECEIPT_KEYS and REQUIRED_KEYS <= set(receipt), '"'"'CHILD_RECEIPT_KEYS'"'"')
    check(receipt.get('"'"'schema'"'"') == '"'"'nox.k1.installed_runtime_resume.v1'"'"' and receipt.get('"'"'request_id'"'"') == REQUEST_ID and
        receipt.get('"'"'source_sha256'"'"') == SOURCE_SHA and receipt.get('"'"'mode'"'"') == '"'"'apply'"'"', '"'"'CHILD_RECEIPT_BINDING'"'"')
    check(receipt.get('"'"'target_hostname_sha256'"'"') == sha(HOST.encode()) and receipt.get('"'"'boot_id_sha256'"'"') == sha(BOOT.encode()), '"'"'CHILD_TARGET_BINDING'"'"')
    check(receipt.get('"'"'previous_request_id'"'"') == '"'"'9b31bff4-8144-4539-883a-433ce5fe1842'"'"','"'"'PREVIOUS_REQUEST_BINDING'"'"')
    for name in ('"'"'native_mutation_attempted'"'"','"'"'effects_unknown'"'"','"'"'journal_created'"'"','"'"'previous_mutations_reconciled'"'"',
                 '"'"'owner_native_housekeeping_may_run'"'"','"'"'owner_rpc_send_attempted'"'"','"'"'owner_rpc_unknown'"'"',
                 '"'"'owner_effects_quiet'"'"','"'"'drain_request_attempted'"'"','"'"'drain_owned'"'"',
                 '"'"'drain_release_attempted'"'"','"'"'drain_released'"'"','"'"'scaler_started'"'"','"'"'manager_started'"'"','"'"'poller_updated'"'"',
                 '"'"'native_feed_may_start'"'"','"'"'independent_services_resumed'"'"','"'"'runtime_observation_requested'"'"','"'"'owner_migration_observed'"'"'):
        check(type(receipt.get(name)) is bool,'"'"'RESUME_BOOL'"'"')
    for name in ('"'"'full_nox_acceptance_verified'"'"','"'"'code_acceptance_claimed'"'"','"'"'actual_restart_verified'"'"',
                 '"'"'bank_or_keys_created'"'"','"'"'boot_callback_changed'"'"','"'"'owner_restart_requested'"'"',
                 '"'"'native_feed_completed_verified'"'"','"'"'registry_written_by_installer'"'"'):
        check(receipt.get(name) is False,'"'"'RESUME_FALSE_SCOPE'"'"')
    for name in ('"'"'source_files_written'"'"','"'"'configuration_files_written'"'"'):
        check(type(receipt.get(name)) is int and receipt[name] == 0,'"'"'NO_SOURCE_CONFIG_REWRITE'"'"')
    check(type(receipt.get('"'"'previous_postimages_verified'"'"')) is int and
          0 <= receipt['"'"'previous_postimages_verified'"'"'] <= 23,'"'"'PREVIOUS_POSTIMAGE_COUNT'"'"')
    check(type(receipt.get('"'"'owner_rpc_count'"'"')) is int and 0 <= receipt['"'"'owner_rpc_count'"'"'] <= 12,'"'"'OWNER_RPC_COUNT'"'"')
    check(type(receipt.get('"'"'model_requests_sent_by_installer'"'"')) is int and
          0 <= receipt['"'"'model_requests_sent_by_installer'"'"'] <= 1,'"'"'TRANSLATION_ATTEMPT_COUNT'"'"')
    check((receipt['"'"'status'"'"'] == '"'"'INSTALLED_RUNTIME_RESUMED'"'"' and child.returncode == 0) or
          (receipt['"'"'status'"'"'] in {'"'"'HOLD'"'"','"'"'UNKNOWN_RECONCILE'"'"'} and child.returncode == 2),'"'"'RESUME_STATUS_EXIT'"'"')
    detail = dict(schema='"'"'nox.k1.runtime_resume.detail.v1'"'"',request_id=REQUEST_ID,expires_utc=EXPIRES_UTC,
        identity=live,native_receipt=receipt,child_stderr_sha256=sha(child.stderr),diagnostics=None)
    detail['"'"'files'"'"'] = []
    reply_path = BASE / '"'"'feed-recovery15'"'"' / REQUEST_ID / '"'"'translation_response.json'"'"'
    if os.path.lexists(reply_path):
        reply = read_fixed(reply_path, 262144)
        observed = receipt.get('"'"'runtime_observation'"'"', {}).get('"'"'translation'"'"', {})
        check(observed.get('"'"'response_path'"'"') == str(reply_path) and observed.get('"'"'response_bytes'"'"') == len(reply) and
              observed.get('"'"'response_sha256'"'"') == sha(reply), '"'"'TRANSLATION_REPLY_BINDING'"'"')
        detail['"'"'files'"'"'].append(dict(path=str(reply_path), bytes=len(reply), sha256=sha(reply),
                                   content_b64=base64.b64encode(reply).decode('"'"'ascii'"'"')))
    envelope = encode_envelope(zlib.compress(canonical(detail),6))
    REPORT.update(status='"'"'SEALED_RUNTIME_RESUME_RESULT_READY'"'"', native_receipt_status=receipt['"'"'status'"'"'],
        native_mutation_attempted=receipt['"'"'native_mutation_attempted'"'"'], effects_unknown=receipt['"'"'effects_unknown'"'"'],
        owner_rpc_count=receipt['"'"'owner_rpc_count'"'"'],model_requests_sent=receipt['"'"'model_requests_sent_by_installer'"'"'],
        receipt_sha256=sha(canonical(receipt)),recipient_public_sha256=REPLY_SHA,
        envelope=envelope,envelope_sha256=sha(canonical(envelope)))


if __name__ == '"'"'__main__'"'"':
    try:
        main()
    except BaseException as exc:
        REPORT['"'"'status'"'"'] = '"'"'UNKNOWN_RECONCILE'"'"' if REPORT['"'"'private_execution_requested'"'"'] else '"'"'HOLD'"'"'
        REPORT['"'"'effects_unknown'"'"'] = REPORT['"'"'private_execution_requested'"'"']
        REPORT['"'"'reason'"'"'] = str(exc) if isinstance(exc, Hold) else type(exc).__name__
    print('"'"'NOX_K1_SEALED_RUNTIME_RESUME '"'"' + canonical(REPORT).decode('"'"'ascii'"'"'), flush=True)
    raise SystemExit(0 if REPORT['"'"'status'"'"'] == '"'"'SEALED_RUNTIME_RESUME_RESULT_READY'"'"' else 75)
'
