#!/usr/bin/env bash
set -euo pipefail
exec python3 -I -B - <<'NOX_READBACK_PY'
"""Fixed confidential readback through existing C300; no service or source changes."""
import base64, datetime, hashlib, hmac, json, os, re, socket, stat, subprocess, time, zlib
from pathlib import Path

HOST = '196be165daab'
BOOT = 'be476d3b-8d66-42ec-ad1f-d5316694f7c5'
REQUEST_ID = '95460b37-64ff-4eac-9517-84237cc857aa'
CONTEXT = 'NOX_CHANNEL_REPLY_V1:' + REQUEST_ID
REPLY_PUBLIC = base64.b64decode('LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUlJQm9qQU5CZ2txaGtpRzl3MEJBUUVGQUFPQ0FZOEFNSUlCaWdLQ0FZRUFvejJONHhQUWpFOWorclllTHpuYgpSNWZyZmFRRjVPTXJmSzFWOXpVSHh0M3EwWWRQZUJRRFRBdkM5bitad2pPb3JzMmtwRW04dFR4UUo2N044aGcrCitvZEltTUFENmxTUEZCU1hrTFpKcVpSQ0cyenpkZEVybGRpMk5jVUo3c0E5RGJiRm40empERG5kcG1lenllQkUKM1k1QmdEc2dnQU8vN2NMV2FobEptOVkyTjJhdkEzeHZTQmVDVzdyZDc3Nmo4eGVxSGdHY0pRQk8rckd1enA2SwplTXJOS2NHWDBkU3F2TENJenVXTnVRY1BMSW5KOFdUZS9Ic3VFMng3eTlSbXl5ZElkWE5kd0Jvc1FEMGlBT1cvClV5Sm9aSk9QbXY2ajZNM0dPNEtJUXUrY0FnTCtWUmowZHBoSkJnMTFEZUptNFdjUi9MSEcwOHJzSjRjMEZDYkcKdW5yVW9qRE1iTVluSHdJd2EvbUtMZm5BQkFDM2lzbnpsQmFaaFlyMHFZcm81RUsyRE1mVnp2NzdvVXlWQytlOQp5Y0xIbFFJTkd0b0Q2bnVTdXk2ek80d2tWKzVoV3Nwa2R2cEJJTTdlYUg5ZkNEUkRvenFTbnJQLzF6WVdicjBCCmR5TGtTRnk5ZCs1S05SOUhadjVVQ3RlZFQxek9CWUFkUFV1cnZBVGVCeENWQWdNQkFBRT0KLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg==', validate=True)
REPLY_SHA = '843aa83192aedd5984cbcad2fa4f332d52b0d96a4df5afa47b07ed1272146e21'
DEADLINE = datetime.datetime.fromisoformat('2026-12-14T19:45:00+00:00').timestamp()
REPORT = {'schema': 'nox.k1.closed_readback.v1', 'status': 'HOLD', 'request_id': REQUEST_ID, 'identity': {}, 'native_mutation_attempted': False, 'workload_acceptance_verified': False}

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

"""Define-only inert readback of two catalog-pinned technical candidates.

The approved courier encrypts the returned dictionary. Nothing is imported from
the selected source or ZIP, executed, extracted to disk, or written on K1.
"""


def compat_pinned_readback():
    import base64
    import hashlib
    import io
    import os
    import stat
    import time
    import zipfile

    root = "/workspace/nox/state/compat-1212/"
    targets = (
        ("late/install201.py", 21935,
         "e893e14faf1ebdd390b831834ee15ddbbeb19a471af14ca6c898360943331d78", "source"),
        ("astra3-review-81768620415d92b1/review.zip", 31921,
         "e1127ef7099b5b08e2bff38b34a78e3279fbc7f91866acf6d63b15e1476f1fbb", "zip"),
    )
    target_root = "/opt/nox-kombank-intake-v10e/"
    exact = {
        "54d4c73ae7990d891937c4ecb0ed9e38229eb2d3dd4b6fe4dc67cf3824fab56f": target_root + "scoped-v86-v1/activation.json",
        "e88de362cf794f0ac184402ae43e87916ef407a7df5ce68b1fd006337fe39175": target_root + "scoped-v86-v1/plan.json",
        "20885908375cd685c87b461e315c1d5a92e4e5c12935c265dbbddee9ab0345e4": target_root + "scoped-v86-v1/policy.json",
        "b8a56a4e9bb61a5f8609059a9311fb470e140a8ee531c379d3aebde68b718a5c": target_root + "scoped-load22-v1/activation.json",
        "e7fa52f816d30e157a8bc5d1ac723b752946c24e58c495a13d2d21810cca7f06": target_root + "scoped-load22-v1/plan.json",
        "898e289edb568610896f834ed3cb0f32d037b4ad60bb8f2aedae255c08ffc31f": target_root + "scoped-load22-v1/policy.json",
    }
    limits = dict(seconds=5, archive_entries=128, member_bytes=1024 * 1024,
                  decompressed_bytes=4 * 1024 * 1024,
                  matched_bytes=2 * 1024 * 1024)
    result = dict(
        schema="nox.k1.compat_pinned_readback.v1", status="READBACK_STARTED",
        files=[], archive_members=[], matches=[], errors=[], limits=limits,
        archive_candidates_hashed=0, decompressed_bytes=0, matched_bytes=0,
        native_mutations=0, owner_rpc_attempted=False,
        source_code_executed=False, archive_code_executed=False,
        archive_extracted_to_disk=False, private_key_contents_read=False,
        bank_bytes_read=False, followed_symlinks=False,
        contents_require_encrypted_delivery=True,
        unmatched_archive_contents_returned=False,
        truncated=False, truncated_reasons=[])
    started = time.monotonic()
    dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC

    def truncate(reason):
        result["truncated"] = True
        if reason not in result["truncated_reasons"]:
            result["truncated_reasons"].append(reason)

    def expired():
        if time.monotonic() - started >= limits["seconds"]:
            truncate("TIME_LIMIT")
            return True
        return False

    def identity(st):
        return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
                st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns)

    def pinned_bytes(path, size, expected):
        directory = None
        file_fd = None
        try:
            parts = path.strip("/").split("/")
            directory = os.open("/", dir_flags)
            for component in parts[:-1]:
                child = os.open(component, dir_flags, dir_fd=directory)
                os.close(directory)
                directory = child
            before = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
            if (not stat.S_ISREG(before.st_mode) or before.st_size != size
                    or before.st_uid != 0 or before.st_gid != 0
                    or stat.S_IMODE(before.st_mode) != 0o600):
                return None, "CATALOG_METADATA_CHANGED"
            file_fd = os.open(parts[-1], file_flags, dir_fd=directory)
            if identity(os.fstat(file_fd)) != identity(before):
                return None, "CHANGED_BEFORE_READ"
            chunks = []
            remaining = size
            while remaining:
                if expired():
                    return None, "TIME_LIMIT"
                chunk = os.read(file_fd, min(65536, remaining))
                if not chunk:
                    return None, "SHORT_READ"
                chunks.append(chunk)
                remaining -= len(chunk)
            if (identity(os.fstat(file_fd)) != identity(before)
                    or identity(os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)) != identity(before)):
                return None, "CHANGED_DURING_READ"
            data = b"".join(chunks)
            if hashlib.sha256(data).hexdigest() != expected:
                return None, "CATALOG_SHA_CHANGED"
            return data, "EXACT_CATALOG_BYTES"
        except FileNotFoundError:
            return None, "ABSENT"
        except OSError:
            return None, "UNAVAILABLE"
        finally:
            if file_fd is not None:
                os.close(file_fd)
            if directory is not None:
                os.close(directory)

    def inspect_zip(data, archive_path):
        try:
            with zipfile.ZipFile(io.BytesIO(data), "r") as archive:
                members = archive.infolist()
                if len(members) > limits["archive_entries"]:
                    truncate("ARCHIVE_ENTRY_LIMIT")
                    return
                seen = set()
                for member in members:
                    if expired():
                        return
                    name = member.filename
                    mode = member.external_attr >> 16
                    kind = ("directory" if member.is_dir() else
                            "symlink" if stat.S_ISLNK(mode) else "regular")
                    row = dict(path=name, kind=kind, bytes=member.file_size,
                               compressed_bytes=member.compress_size,
                               encrypted=bool(member.flag_bits & 1))
                    result["archive_members"].append(row)
                    parts = name.replace("\\", "/").split("/")
                    if (name in seen or name.startswith(("/", "\\"))
                            or ".." in parts or "\\" in name or len(name) > 1024):
                        row["status"] = "UNSAFE_OR_DUPLICATE_NAME_NOT_READ"
                        continue
                    seen.add(name)
                    lower = name.lower()
                    basename = parts[-1].lower()
                    sensitive = any(x in lower for x in (
                        "secret", "credential", "private", "ed25519", ".pem", ".key"))
                    selected = (basename.endswith(".json") and
                                any(x in basename for x in ("policy", "plan", "activation", "v86", "load22")))
                    if sensitive or not selected or kind != "regular" or row["encrypted"]:
                        row["status"] = "METADATA_ONLY"
                        continue
                    if member.file_size < 0 or member.file_size > limits["member_bytes"]:
                        row["status"] = "MEMBER_SIZE_LIMIT"
                        truncate("MEMBER_SIZE_LIMIT")
                        continue
                    if member.file_size > limits["decompressed_bytes"] - result["decompressed_bytes"]:
                        row["status"] = "DECOMPRESSION_BYTE_LIMIT"
                        truncate("DECOMPRESSION_BYTE_LIMIT")
                        continue
                    with archive.open(member, "r") as stream:
                        payload = stream.read(limits["member_bytes"] + 1)
                    result["decompressed_bytes"] += len(payload)
                    if len(payload) != member.file_size:
                        row["status"] = "MEMBER_SIZE_MISMATCH"
                        result["errors"].append("MEMBER_SIZE_MISMATCH")
                        continue
                    digest = hashlib.sha256(payload).hexdigest()
                    row["sha256"] = digest
                    result["archive_candidates_hashed"] += 1
                    if digest not in exact:
                        row["status"] = "NO_EXACT_TARGET_MATCH"
                        continue
                    if any(item["sha256"] == digest for item in result["matches"]):
                        row["status"] = "DUPLICATE_EXACT_TARGET"
                        continue
                    if len(payload) > limits["matched_bytes"] - result["matched_bytes"]:
                        row["status"] = "RETURN_BYTE_LIMIT"
                        truncate("RETURN_BYTE_LIMIT")
                        continue
                    row["status"] = "EXACT_TARGET_BYTES_RETURNED_ENCRYPTED"
                    result["matches"].append(dict(
                        archive_path=archive_path, member_path=name,
                        target_path=exact[digest], bytes=len(payload), sha256=digest,
                        content_b64=base64.b64encode(payload).decode("ascii")))
                    result["matched_bytes"] += len(payload)
        except (OSError, ValueError, RuntimeError, NotImplementedError, zipfile.BadZipFile):
            result["errors"].append("ZIP_UNAVAILABLE_OR_INVALID")

    for relative, size, expected, category in targets:
        if expired():
            break
        path = root + relative
        data, status = pinned_bytes(path, size, expected)
        row = dict(path=path, bytes=size, expected_sha256=expected,
                   candidate_type=category, status=status)
        result["files"].append(row)
        if data is None:
            result["errors"].append(status)
            continue
        row["sha256"] = expected
        if category == "source":
            row["content_b64"] = base64.b64encode(data).decode("ascii")
        else:
            inspect_zip(data, path)
    result["status"] = "PINNED_CANDIDATES_OBSERVED" if not result["errors"] else "PARTIAL_OR_UNAVAILABLE"
    result["elapsed_ms"] = int((time.monotonic() - started) * 1000)
    return result


def main():
    live = {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid(),
            'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}
    REPORT['identity'] = live
    check(live['hostname'] == HOST and live['uid'] == live['euid'] == 0 and live['boot_id'] == BOOT, 'TARGET_BINDING')
    check(time.time() < DEADLINE, 'READBACK_EXPIRED')
    result = compat_pinned_readback()
    detail = {'schema': 'nox.k1.closed_readback.detail.v1', 'request_id': REQUEST_ID,
        'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'identity': live,
        'compat_pinned_readback': result, 'native_mutation_attempted': False,
        'owner_rpc_attempted': False, 'private_key_bytes_read': False}
    plain = canonical(detail)
    check(len(plain) <= 4 * 1024 * 1024, 'DETAIL_LIMIT')
    envelope = encode_envelope(zlib.compress(plain, 6))
    REPORT.update(status='ENCRYPTED_READBACK_READY', recipient_public_sha256=REPLY_SHA,
        file_count=2, readable_file_count=sum(row.get('status') == 'EXACT_CATALOG_BYTES' for row in result['files']),
        envelope=envelope, envelope_sha256=sha(canonical(envelope)))
    check(len(canonical(REPORT)) <= 4 * 1024 * 1024 - 1024, 'PUBLIC_RECEIPT_LIMIT')

if __name__ == '__main__':
    try: main()
    except BaseException as exc:
        REPORT.pop('envelope', None); REPORT.pop('envelope_sha256', None)
        REPORT.update(status='HOLD', reason=str(exc) if isinstance(exc, Hold) else type(exc).__name__)
    print('NOX_K1_CLOSED_READBACK ' + canonical(REPORT).decode('ascii'), flush=True)
    raise SystemExit(0 if REPORT['status'] == 'ENCRYPTED_READBACK_READY' else 75)
NOX_READBACK_PY
