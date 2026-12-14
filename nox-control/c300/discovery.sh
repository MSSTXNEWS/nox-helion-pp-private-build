#!/usr/bin/env bash
# Read-only discovery; no service, configuration, ledger, or credential changes.
set -euo pipefail
exec python3 -I -B - <<'PY'
import configparser, datetime, hashlib, json, os, pathlib, re, shlex, socket, stat, time

BASE = '/workspace/nox'
ROOTS = [BASE + '/ops', BASE + '/state/ops', BASE + '/backups', BASE + '/backup',
         BASE + '/config', BASE + '/state', BASE]
PRUNE = {'models', 'weights', 'cache', 'caches', '.cache', 'node_modules', '.git',
         '.venv', 'venv', 'venv_mem', 'runners', '__pycache__', 'site-packages'}
KNOWN = ['/bin/bash', '/entrypoint.sh', '/etc/supervisor/conf.d/nox_api_bridge.conf', '/etc/supervisor/conf.d/nox_bge_m3_embed.conf', '/etc/supervisor/conf.d/nox_body_t3.conf', '/etc/supervisor/conf.d/nox_cascade_canonical_judge.conf', '/etc/supervisor/conf.d/nox_cascade_draft_recovery.conf', '/etc/supervisor/conf.d/nox_flux2_canon.conf', '/etc/supervisor/conf.d/nox_mem.conf', '/etc/supervisor/conf.d/nox_model_manager.conf', '/etc/supervisor/conf.d/nox_ru_en.conf', '/etc/supervisor/conf.d/nox_runtime_activity.conf', '/etc/supervisor/conf.d/nox_runtime_optimizer.conf', '/etc/supervisor/conf.d/nox_searxng.conf', '/etc/supervisor/conf.d/nox_stt_cpu_canon.conf', '/etc/supervisor/conf.d/nox_task_admin.conf', '/etc/supervisor/conf.d/nox_tts_stream_canon.conf', '/etc/supervisor/conf.d/nox_web_chat_auth.conf', '/etc/supervisor/conf.d/nox_web_frontend.conf', '/etc/supervisor/conf.d/nox_web_legal.conf', '/etc/supervisor/conf.d/nox_web_research.conf', '/etc/supervisor/conf.d/nox_web_server.conf', '/root/onstart.sh', '/usr/bin/nice', '/usr/bin/python3', '/venv/main/bin/python3.10', '/workspace/nox/agent/nox_ops/common.py', '/workspace/nox/agent/nox_ops/selftask.py', '/workspace/nox/agent/nox_ops/task_admin.py', '/workspace/nox/bin/llama-server', '/workspace/nox/c300_voice/voice/stt_server.py', '/workspace/nox/c300_voice/voice/tts_server.py', '/workspace/nox/canon_night/embed_server.py', '/workspace/nox/config/model_assets.v5.json', '/workspace/nox/config/operations.v5.json', '/workspace/nox/config/serving_profiles.v6.json', '/workspace/nox/config/swarm_capacity.v5.json', '/workspace/nox/imgsvc/flux2_canonical.py', '/workspace/nox/models/trained_synergy/body_inkling2_prime_v11/17af4d352096/Inkling-2-Mini-Prime-v1.1-Q4_K_M.gguf', '/workspace/nox/ops/api_bridge/api_bridge.py', '/workspace/nox/ops/body_t3/body_t3_loop.py', '/workspace/nox/ops/draw/ru_en_translate.py', '/workspace/nox/ops/nox_manager/nox_manager_loop.py', '/workspace/nox/ops/nox_runtime_optimizer.py', '/workspace/nox/ops/nox_web8080.py', '/workspace/nox/ops/publish_nox_runtime.py', '/workspace/nox/ops/web_chat_auth/run_caddy.sh', '/workspace/nox/ops/web_services/aux_http.py', '/workspace/nox/ops/web_services/run_web.py', '/workspace/nox/state/model_assets_v5/maintenance.json', '/workspace/nox/state/ops/idlefeeding07/maintenance.closed.json', '/workspace/nox/state/ops/megaprint-05/maintenance.closed.json', '/workspace/nox/svc/mem/nox_mem.py', '/workspace/nox/svc/mem/nox_rerank.py', '/workspace/nox/tools/searxng/venv/bin/python', '/workspace/nox/venv/bin/python', '/workspace/nox/venv_mem/bin/python', '/workspace/nox/voice/venv/bin/python', '/workspace/nox/voice_venv/bin/python']
MAX_CANDIDATES, MAX_DIRS, MAX_ENTRIES = 2000, 10000, 200000
MAX_READ, MAX_TOTAL_READ, MAX_JSON = 2097152, 67108864, 786432
deadline = time.monotonic() + 30
counts = {'directories': 0, 'entries': 0, 'candidates': 0, 'read_bytes': 0,
          'pruned_directories': 0, 'errors': 0, 'output_rows_removed': 0}
truncated = []
seen_paths, seen_dirs = set(), set()


def error(exc):
    return {'error_type': type(exc).__name__, 'errno': getattr(exc, 'errno', None)}


def meta(path):
    out = {'path': str(path)}
    try:
        s = os.lstat(path)
        kind = 'regular' if stat.S_ISREG(s.st_mode) else 'directory' if stat.S_ISDIR(s.st_mode) else 'symlink' if stat.S_ISLNK(s.st_mode) else 'other'
        out.update(status='OBSERVED', kind=kind, size=s.st_size, uid=s.st_uid,
                   mode=format(stat.S_IMODE(s.st_mode), '04o'), mtime_ns=s.st_mtime_ns)
        if kind == 'symlink':
            try:
                target = os.stat(path)
                out.update(target_exists=True, target_size=target.st_size,
                           target_regular=stat.S_ISREG(target.st_mode))
            except OSError as exc:
                out.update(target_exists=False, target_error=error(exc))
    except FileNotFoundError:
        out['status'] = 'ABSENT'
    except OSError as exc:
        out.update(status='UNAVAILABLE', **error(exc))
    return out


def safe_path(value):
    return isinstance(value, str) and len(value) <= 512 and re.fullmatch(r'[A-Za-z0-9_./+ -]+', value) is not None and value.startswith(('/workspace/', '/etc/supervisor/', '/opt/', '/venv/', '/usr/', '/root/', 'etc/supervisor/', 'ops/', 'config/', 'state/'))


def json_facts(value, pointer='', depth=0, rows=None):
    if rows is None:
        rows = []
    if depth > 7 or len(rows) >= 80:
        return rows
    if isinstance(value, dict):
        for key, child in list(value.items())[:300]:
            key = str(key)
            if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', key):
                continue
            field = key.lower()
            p = pointer + '/' + key
            if field in {'path', 'backup', 'backup_path', 'config_path', 'source_path', 'target_path', 'model_path', 'model_file', 'gguf_path', 'launcher_path'} and safe_path(child):
                rows.append({'field': p, 'value': child})
            elif field in {'profile_id', 'active_profile_id', 'active_profile', 'body_profile', 'current_profile', 'default_profile_code', 'profile_code', 'model_slots', 'normal_pool', 'idle_pool', 'port'} and isinstance(child, (int, float)) and not isinstance(child, bool):
                rows.append({'field': p, 'value': child})
            elif field in {'sha256', 'model_sha256', 'config_sha256'} and isinstance(child, str) and re.fullmatch(r'[0-9a-f]{64}', child):
                rows.append({'field': p, 'value': child})
            if isinstance(child, (dict, list)):
                json_facts(child, p, depth + 1, rows)
            if len(rows) >= 80:
                break
    elif isinstance(value, list):
        for i, child in enumerate(value[:100]):
            json_facts(child, pointer + '/' + str(i), depth + 1, rows)
            if len(rows) >= 80:
                break
    return rows[:80]


def inspect(path, parse=False):
    out = meta(path)
    if out.get('kind') != 'regular':
        return out
    if out['size'] > MAX_READ or counts['read_bytes'] + out['size'] > MAX_TOTAL_READ:
        out['sha256_status'] = 'SIZE_OR_TOTAL_READ_LIMIT'
        return out
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as f:
            before = os.fstat(f.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError('FILE_TYPE')
            raw = f.read(MAX_READ + 1)
            after = os.fstat(f.fileno())
        counts['read_bytes'] += len(raw)
        if len(raw) != before.st_size or len(raw) > MAX_READ or any(getattr(before, k) != getattr(after, k) for k in ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns')):
            out['sha256_status'] = 'CHANGED_OR_LIMIT'
            return out
        out['sha256'] = hashlib.sha256(raw).hexdigest()
        if parse and '.conf' in pathlib.Path(path).name:
            cfg = configparser.RawConfigParser(interpolation=None, strict=False)
            cfg.read_string(raw.decode('utf-8'))
            programs = []
            for section in cfg.sections():
                if not section.startswith('program:'):
                    continue
                name = section[8:]
                if not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', name):
                    continue
                command = cfg.get(section, 'command', fallback='')
                try:
                    argv = shlex.split(command)
                except ValueError:
                    argv = []
                exe = os.path.basename(argv[0]) if argv else None
                if exe and not re.fullmatch(r'[A-Za-z0-9_.+-]{1,80}', exe):
                    exe = None
                directory = cfg.get(section, 'directory', fallback=None)
                ports = sorted({int(x) for x in re.findall(r'(?<!\S)--(?:port|listen-port)(?:=|\s+)([0-9]{1,5})(?=\s|$)', command) if 0 < int(x) < 65536})
                programs.append({'name': name, 'executable_basename': exe,
                                 'directory': directory if safe_path(directory) else None,
                                 'autostart': cfg.get(section, 'autostart', fallback=None) if cfg.get(section, 'autostart', fallback=None) in ('true', 'false') else None,
                                 'autorestart': cfg.get(section, 'autorestart', fallback=None) if cfg.get(section, 'autorestart', fallback=None) in ('true', 'false', 'unexpected') else None,
                                 'priority': cfg.getint(section, 'priority', fallback=None),
                                 'ports': ports})
            out['programs'] = programs[:100]
        elif parse and str(path).endswith('.json'):
            out['json_facts'] = json_facts(json.loads(raw))
    except Exception as exc:
        out['inspection_error'] = error(exc)
    return out


def candidate(name):
    lower = name.lower()
    return ('.conf' in lower or
            lower.endswith(('.sh', '.py', '.service')) and re.search(r'boot|onstart|startup|restore|recover|launch|supervisor|entrypoint|runner_guard|run_web|start_nox', lower) is not None or
            lower.endswith('.json') and re.search(r'manifest|maintenance|profile|supervisor|model_assets|swarm_capacity|operations', lower) is not None)


def priority(name):
    return (0 if re.search(r'backup|restore|supervisor|boot|startup|deploy|config', name, re.I) else 1, name)


def walk_error(exc):
    counts['errors'] += 1


known = [inspect(path, parse=str(path).endswith(('.conf', '.json'))) for path in KNOWN]
rows = []
for root in ROOTS:
    if not os.path.isdir(root) or os.path.islink(root):
        continue
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False, onerror=walk_error):
        if current in seen_dirs:
            dirs[:] = []
            continue
        seen_dirs.add(current)
        counts['directories'] += 1
        depth = len(pathlib.Path(current).relative_to(root).parts)
        kept = [d for d in dirs if d.lower() not in PRUNE and not d.lower().startswith(('venv_', '.venv')) and not os.path.islink(os.path.join(current, d))]
        counts['pruned_directories'] += len(dirs) - len(kept)
        dirs[:] = sorted(kept, key=priority) if depth < 8 else []
        if depth >= 8 and kept:
            truncated.append('DEPTH_LIMIT')
        for name in sorted(files, key=priority):
            counts['entries'] += 1
            if time.monotonic() > deadline or counts['entries'] > MAX_ENTRIES or counts['directories'] > MAX_DIRS or len(rows) >= MAX_CANDIDATES:
                truncated.append('TIME_OR_COUNT_LIMIT')
                break
            path = os.path.join(current, name)
            if path in seen_paths or not candidate(name):
                continue
            seen_paths.add(path)
            rows.append(inspect(path, parse=True))
            counts['candidates'] += 1
        if 'TIME_OR_COUNT_LIMIT' in truncated:
            break
    if 'TIME_OR_COUNT_LIMIT' in truncated:
        break

processes = []
for entry in list(os.scandir('/proc'))[:20000]:
    if not entry.name.isdigit():
        continue
    pid = int(entry.name)
    try:
        exe = os.readlink('/proc/' + entry.name + '/exe')
        basename = os.path.basename(exe).removesuffix(' (deleted)')
        if pid != 1 and basename not in {'Runner.Listener', 'supervisord', 'sshd'}:
            continue
        rawstat = pathlib.Path('/proc/' + entry.name + '/stat').read_text()
        fields = rawstat[rawstat.rfind(')') + 2:].split()
        item = {'pid': pid, 'executable_path': exe, 'start_ticks': int(fields[19])}
        if pid == 1:
            cmdline = pathlib.Path('/proc/1/cmdline').read_bytes()[:65536]
            item['cmdline_sha256'] = hashlib.sha256(cmdline).hexdigest()
            paths = [arg.decode('utf-8', 'replace') for arg in cmdline.split(b'\0')]
            item['script_metadata'] = [inspect(x) for x in paths if safe_path(x) and x.endswith(('.sh', '.py'))][:8]
        processes.append(item)
    except (OSError, ValueError, IndexError):
        continue

boot = pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip()
report = {'schema': 'nox.k1.readonly_discovery.v1',
          'observed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'identity': {'hostname': socket.gethostname(), 'uid': os.getuid(), 'euid': os.geteuid(), 'boot_id': boot},
          'roots': ROOTS, 'limits': {'depth_per_root': 8, 'candidates': MAX_CANDIDATES, 'read_bytes': MAX_TOTAL_READ, 'json_bytes': MAX_JSON},
          'counts': counts, 'truncated': sorted(set(truncated)), 'known_paths': known,
          'candidates': rows, 'processes': processes,
          'native_mutation_attempted': False, 'workload_acceptance_verified': False}
def encode():
    return json.dumps(report, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
encoded = encode()
while len(encoded.encode()) > MAX_JSON and report['candidates']:
    report['candidates'].pop()
    counts['output_rows_removed'] += 1
    report['truncated'] = sorted(set(report['truncated'] + ['OUTPUT_LIMIT']))
    encoded = encode()
print('NOX_K1_READ_ONLY_DISCOVERY ' + encoded)
PY
