#!/usr/bin/env python3
from __future__ import annotations
import datetime, fcntl, hashlib, json, os, pathlib, py_compile, re, shutil, socket, sqlite3, subprocess, sys, time, urllib.request
ROOT, NOW = pathlib.Path("/workspace/nox"), int(time.time())
sys.path.insert(0, str(ROOT / "services/nox_core"))
for sf in (ROOT / "channel/STOP", ROOT / "STOP", ROOT / "state/STOP", pathlib.Path("/run/nox/STOP")):
    if sf.exists():
        print(json.dumps({"ok": False, "status": "STOP_ACTIVE", "hit": str(sf)}))
        sys.exit(2)
ssd_0 = round(shutil.disk_usage("/workspace").free / (1024 ** 3), 2)
if ssd_0 < 22.0:
    print(json.dumps({"ok": False, "status": "BREACH_SSD", "ssd": ssd_0}))
    sys.exit(2)
rep = {"version": "v13.4", "ts": NOW, "utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "p1_col34_col35_col37_patch": {}, "p2_drive_bus_pull_and_acks": {}, "p3_col37_canon_selfwrite_swarm": {}, "p4_cascade_11port_branches_20patch": {}, "p5_e2e_chat_master": {}, "restarts": [], "ok": False}
tx_b = []
def _tx(dst: pathlib.Path, txt: str, mode: int = 0) -> dict:
    raw = txt.encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()[:16]
    if dst.is_file() and dst.read_bytes() == raw:
        return {"status": "UNCHANGED", "sha16": sha}
    if dst.is_file():
        bak = dst.with_name(f"{dst.name}.bak_v134_{NOW}")
        shutil.copy2(dst, bak)
        tx_b.append((bak, dst))
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f"_tmp_{os.getpid()}_{dst.name}")
    tmp.write_bytes(raw)
    if dst.suffix == ".py":
        py_compile.compile(str(tmp), doraise=True)
    os.replace(tmp, dst)
    if mode:
        dst.chmod(mode)
    return {"status": "PATCHED", "sha16": sha}
def _wait_url(u: str, tries: int = 24) -> bool:
    for _ in range(tries):
        try:
            with urllib.request.urlopen(u, timeout=1.5) as r:
                if r.status == 200: return True
        except Exception: time.sleep(0.5)
    return False
def _probe(u: str, to: float = 3.0) -> dict:
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(u, timeout=to) as r:
            return {"up": r.status == 200, "ms": round((time.perf_counter() - t0) * 1000, 1)}
    except Exception as e:
        return {"up": False, "ms": round((time.perf_counter() - t0) * 1000, 1), "err": type(e).__name__}
def _post(u: str, obj: dict, to: float = 30.0) -> dict:
    t0 = time.perf_counter()
    try:
        rq = urllib.request.Request(u, data=json.dumps(obj, ensure_ascii=False).encode("utf-8"), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(rq, timeout=to) as r:
            return {"ok": True, "ms": round((time.perf_counter() - t0) * 1000, 1), "data": json.loads(r.read().decode("utf-8", "replace"))}
    except Exception as e:
        return {"ok": False, "ms": round((time.perf_counter() - t0) * 1000, 1), "err": f"{type(e).__name__}:{str(e)[:120]}"}
def _restart(pid: int, svcs: list[str]) -> dict:
    pr = subprocess.run(["supervisorctl", "restart"] + svcs, capture_output=True, text=True, timeout=55)
    rec = {"pass": pid, "svcs": svcs, "rc": pr.returncode, "out": pr.stdout.strip().replace("\n", " | ")[:220]}
    rep["restarts"].append(rec); return rec
def _gpu() -> str:
    return subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.free,memory.total,temperature.gpu", "--format=csv,noheader"], capture_output=True, text=True, timeout=5).stdout.strip()
i1, i2, i3, i4 = " " * 4, " " * 8, " " * 12, " " * 16
try:
    p_c37 = ROOT / "services/nox_core/nox_v134_onemind_drive_bus_puller.py"
    c37_src = "\n".join([
        "#!/usr/bin/env python3",
        "from __future__ import annotations",
        "import hashlib, json, os, pathlib, socket, sqlite3, subprocess, sys, time",
        "ROOT = pathlib.Path(os.environ.get('NOX_ROOT', '/workspace/nox'))",
        "DB_P, SOCK_P = ROOT / 'state/memory/s03_unified_mind.sqlite', pathlib.Path('/run/nox/s03_writer.sock')",
        "OM_DIR, PULL_DIR = ROOT / 'state/omnimind', ROOT / 'state/omnimind_pull'",
        "LOCK_P, P0_LOCK = pathlib.Path('/run/nox/v134_drive_sync.lock'), pathlib.Path('/run/nox/p0_chat_active.lock')",
        "ALLOWED_AGENTS = {'OM-AI-001', 'OM-AI-002', 'OM-AI-003', 'OM-AI-004', 'OM-AI-005'}",
        "MAX_BYTES = 262144",
        "def _db():",
        i1 + "con = sqlite3.connect(str(DB_P), timeout=12.0); con.execute('PRAGMA journal_mode=WAL'); con.execute('PRAGMA busy_timeout=12000')",
        i1 + "for ddl in ('CREATE TABLE IF NOT EXISTS v133_omnimind_imports (event_id TEXT PRIMARY KEY, ts INTEGER, agent_id TEXT, schema_ver TEXT, payload_sha256 TEXT, committed_revision TEXT, s03_status TEXT, payload_json TEXT)', 'CREATE TABLE IF NOT EXISTS v131_omnimind_agents (agent_id TEXT PRIMARY KEY, organ_role TEXT, provider TEXT, model_profile TEXT, capabilities TEXT, status TEXT, updated_ts INTEGER)', 'CREATE TABLE IF NOT EXISTS v131_omnimind_autotasks (task_id TEXT PRIMARY KEY, ts INTEGER, origin_agent TEXT, title TEXT, roi_score REAL, status TEXT, receipt_sha TEXT)', 'CREATE TABLE IF NOT EXISTS v134_council_responses (event_id TEXT PRIMARY KEY, ts INTEGER, correlation_id TEXT, agent_id TEXT, payload_sha256 TEXT, committed_revision TEXT, status TEXT, body_json TEXT)'): con.execute(ddl)",
        i1 + "return con",
        "def _emit(t: str, p: dict) -> None:",
        i1 + "if SOCK_P.exists():",
        i2 + "try: s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(0.1); s.connect(str(SOCK_P)); s.sendall((json.dumps({'op': 'emit_bus', 'topic': t, 'source': 'COL-37', 'payload': p}, ensure_ascii=False) + '\\n').encode()); s.recv(128); s.close()",
        i2 + "except OSError: _e = 1",
        "def _csha(obj) -> str:",
        i1 + "return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()",
        "def _rclone_rem() -> tuple[pathlib.Path, str]:",
        i1 + "cfg = ROOT / 'secrets/drive_media_gdrive.conf'",
        i1 + "if not cfg.is_file(): return cfg, ''",
        i1 + "try:",
        i2 + "out = subprocess.run(['rclone', '--config', str(cfg), 'listremotes'], capture_output=True, text=True, timeout=5).stdout.strip().splitlines()",
        i2 + "return cfg, (out[0].strip() if out else '')",
        i1 + "except Exception: return cfg, ''",
        "def flock_push_drive(sync: bool = False) -> dict:",
        i1 + "cfg, rem = _rclone_rem()",
        i1 + "if not rem: return {'ok': False, 'err': 'NO_RCLONE_REMOTE'}",
        i1 + "LOCK_P.parent.mkdir(parents=True, exist_ok=True)",
        i1 + "cmd = ['flock', '-n', str(LOCK_P), 'rclone', '--config', str(cfg), '--timeout', '45s', '--contimeout', '15s', 'copy', str(OM_DIR), f'{rem}NOX OMNIMIND — External Megamind']",
        i1 + "try:",
        i2 + "if sync:",
        i3 + "pr = subprocess.run(cmd, capture_output=True, text=True, timeout=55)",
        i3 + "return {'ok': pr.returncode == 0, 'rc': pr.returncode, 'mode': 'FLOCK_SYNC_PUSH'}",
        i2 + "subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)",
        i2 + "return {'ok': True, 'mode': 'FLOCK_ASYNC_PUSH', 'remote': rem}",
        i1 + "except Exception as e: return {'ok': False, 'err': type(e).__name__}",
        "def ingest_envelope(env: dict, src_name: str = '') -> dict:",
        i1 + "now = int(time.time()); ag = str(env.get('agent_id') or '').strip()",
        i1 + "if ag not in ALLOWED_AGENTS: return {'ok': False, 'status': 'REJECT_AGENT', 'agent_id': ag, 'src': src_name}",
        i1 + "et = str(env.get('type') or env.get('schema') or 'DELTA').upper()",
        i1 + "if any(k in et for k in ('SHELL', 'EXEC', 'BASH', 'SH_CMD')) or 'cmd' in env: return {'ok': False, 'status': 'REJECT_DATA_ONLY_POLICY', 'src': src_name}",
        i1 + "ev_id = str(env.get('event_id') or f'OM-EV-{now}-{hashlib.sha256(src_name.encode()).hexdigest()[:6]}')",
        i1 + "pl = env.get('payload') if isinstance(env.get('payload'), dict) else (env.get('body') if isinstance(env.get('body'), dict) else env)",
        i1 + "full_s = json.dumps(pl, ensure_ascii=False, sort_keys=True)",
        i1 + "sha = str(env.get('payload_sha256') or _csha(pl))",
        i1 + "calc_sha = _csha(pl); rev = f'S03-V134-{now}-{calc_sha[:8]}'",
        i1 + "con = _db(); row = con.execute('SELECT payload_sha256, committed_revision, s03_status FROM v133_omnimind_imports WHERE event_id=?', (ev_id,)).fetchone()",
        i1 + "if row:",
        i2 + "con.close()",
        i2 + "st = 'DUPLICATE' if (row[0] in (sha, calc_sha)) else 'CONFLICT'",
        i2 + "rec = {'ok': st == 'DUPLICATE', 'status': st, 'event_id': ev_id, 'agent_id': ag, 'payload_sha256': row[0], 'incoming_sha256': calc_sha, 'committed_revision': row[1], 's03_write_status': st, 'ts': now}",
        i1 + "else:",
        i2 + "con.execute('INSERT INTO v133_omnimind_imports VALUES (?,?,?,?,?,?,?,?)', (ev_id, now, ag, et[:80], calc_sha, rev, 'COMMITTED_DURABLE', full_s))",
        i2 + "if 'COUNCIL' in et:",
        i3 + "cid = str(env.get('correlation_id') or 'OM-COUNCIL-20261225-001')",
        i3 + "con.execute('INSERT OR REPLACE INTO v134_council_responses VALUES (?,?,?,?,?,?,?,?)', (ev_id, now, cid, ag, calc_sha, rev, 'COMMITTED_DURABLE', full_s))",
        i2 + "elif 'PASSPORT' in et or 'REG' in ev_id.upper():",
        i3 + "role = str(pl.get('role') or pl.get('organ_role') or 'FEDERATED_ORGAN')",
        i3 + "prov = str(pl.get('provider') or 'External'); mdl = str(pl.get('model') or pl.get('model_profile') or 'External_AI')",
        i3 + "caps = ','.join(pl.get('capabilities') or []) if isinstance(pl.get('capabilities'), list) else str(pl.get('capabilities') or '')",
        i3 + "con.execute('INSERT OR REPLACE INTO v131_omnimind_agents VALUES (?,?,?,?,?,?,?)', (ag, role, prov, mdl, caps, 'PENDING_OWNER_ACK', now))",
        i2 + "elif 'TASK_OFFER' in et or 'TASK' in et:",
        i3 + "tid = 'OMT-' + hashlib.sha256(f'{ev_id}:{ag}'.encode()).hexdigest()[:10]",
        i3 + "title = str(pl.get('title') or pl.get('summary') or ev_id)[:180]",
        i3 + "con.execute('INSERT OR REPLACE INTO v131_omnimind_autotasks VALUES (?,?,?,?,?,?,?)', (tid, now, ag, title, float(pl.get('roi_score') or 0.90), 'QUEUED_FOR_TASKADMIN', calc_sha[:16]))",
        i2 + "con.commit(); con.close()",
        i2 + "rec = {'ok': True, 'status': 'COMMITTED_DURABLE', 'event_id': ev_id, 'agent_id': ag, 'type': et, 'payload_sha256': calc_sha, 'committed_revision': rev, 's03_write_status': 'COMMITTED_DURABLE', 'ts': now}",
        i1 + "rp = OM_DIR / '03_BUS/RECEIPTS' / f'ACK_{ev_id}.json'; rp.parent.mkdir(parents=True, exist_ok=True); rp.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + '\\n', encoding='utf-8')",
        i1 + "_emit('omnimind.v134.ingested', {'event_id': ev_id, 'agent_id': ag, 'status': rec['status']}); return rec",
        "def pull_and_process_drive_bus() -> dict:",
        i1 + "t0, now = time.perf_counter(), int(time.time())",
        i1 + "for sf in (ROOT / 'channel/STOP', ROOT / 'STOP', ROOT / 'state/STOP', pathlib.Path('/run/nox/STOP')):",
        i2 + "if sf.exists(): return {'ok': False, 'status': 'STOP_ACTIVE'}",
        i1 + "cfg, rem = _rclone_rem()",
        i1 + "if not rem: return {'ok': False, 'err': 'NO_RCLONE_REMOTE'}",
        i1 + "pulled, results = [], []",
        i1 + "for sub in ('02_AGENTS', '03_BUS/INBOX', '06_BOARDS/COUNCIL'):",
        i2 + "dst = PULL_DIR / sub; dst.mkdir(parents=True, exist_ok=True)",
        i2 + "pr = subprocess.run(['flock', '-w', '15', str(LOCK_P), 'rclone', '--config', str(cfg), '--timeout', '30s', '--contimeout', '10s', '--include', '*.json', 'copy', f'{rem}NOX OMNIMIND — External Megamind/{sub}', str(dst)], capture_output=True, text=True, timeout=40)",
        i2 + "pulled.append({'sub': sub, 'rc': pr.returncode})",
        i2 + "for fp in sorted(dst.glob('*.json')):",
        i3 + "if fp.stat().st_size > MAX_BYTES or fp.name.startswith('AGENTS_REGISTRY_LIVE'): continue",
        i3 + "try:",
        i4 + "env = json.loads(fp.read_text(encoding='utf-8', errors='replace'))",
        i4 + "if isinstance(env, dict) and env.get('agent_id') in ALLOWED_AGENTS: results.append(ingest_envelope(env, fp.name))",
        i3 + "except Exception as e: results.append({'ok': False, 'src': fp.name, 'err': type(e).__name__})",
        i1 + "push_r = flock_push_drive(sync=False)",
        i1 + "return {'ok': all(p['rc'] == 0 for p in pulled), 'schema': 'nox.onemind.drive_bus_pull.v134', 'pulled': pulled, 'processed_count': len(results), 'results': results[:20], 'push': push_r, 'ms': round((time.perf_counter() - t0) * 1000, 1)}",
        "if __name__ == '__main__': print(json.dumps(pull_and_process_drive_bus(), ensure_ascii=False))",
        "",
    ])
    c37_r = _tx(p_c37, c37_src, 0o755)

    p_c35 = ROOT / "services/nox_core/nox_v132_true_cascade_brain_synthesizer.py"
    c35_src = "\n".join([
        "#!/usr/bin/env python3",
        "from __future__ import annotations",
        "import concurrent.futures, datetime, json, os, pathlib, re, shutil, socket, subprocess, sys, time, urllib.request",
        "ROOT = pathlib.Path(os.environ.get('NOX_ROOT', '/workspace/nox'))",
        "sys.path.insert(0, str(ROOT / 'services/nox_core'))",
        "SOCK_P = pathlib.Path('/run/nox/s03_writer.sock')",
        "GEO_CACHE, SEED_TRAJ = ROOT / 'state/mind/geoip_cache.json', ROOT / 'state/distill/golden_trajectories.jsonl'",
        "LAST_FRAME_P, P0_LOCK = ROOT / 'state/mind/last_anima_frame.json', pathlib.Path('/run/nox/p0_chat_active.lock')",
        "HW_ASK_RE = re.compile(r'(температур|gpu|гпу|vram|видеокарт|сервер|k1|к1|диск|ssd|ram|озу|сколько слот|статус систем|желез|телеметр|мониторинг)', re.I)",
        "MEM_CMD_RE = re.compile(r'(запомни|забудь|удали факт|какой город|в каком городе|что ты помнишь|скажи точно|назови слово|повтори)', re.I)",
        "SOCIAL_RE = re.compile(r'^(привет|как дела|доброе|добрый|здравств|хай|йо|ку|что нового|как ты|чем занят)', re.I)",
        "WDAYS = ('понедельник', 'вторник', 'среда', 'четверг', 'пятница', 'суббота', 'воскресенье')",
        "_MID_CACHE: dict[int, tuple[float, list[str]]] = {}",
        "def _touch_p0() -> None:",
        i1 + "try: P0_LOCK.parent.mkdir(parents=True, exist_ok=True); P0_LOCK.write_text(str(int(time.time())), encoding='utf-8')",
        i1 + "except Exception: _e = 1",
        "def _port_models(port: int) -> list[str]:",
        i1 + "now = time.time(); hit = _MID_CACHE.get(port)",
        i1 + "if hit and (now - hit[0]) < 60.0: return hit[1]",
        i1 + "try:",
        i2 + "with urllib.request.urlopen(f'http://127.0.0.1:{port}/v1/models', timeout=1.5) as r:",
        i3 + "ids = [str(x.get('id')) for x in (json.loads(r.read().decode('utf-8', 'replace')).get('data') or []) if x.get('id')]",
        i2 + "_MID_CACHE[port] = (now, ids); return ids",
        i1 + "except Exception: return []",
        "def _pick_model(port: int, prefs: tuple[str, ...]) -> str:",
        i1 + "ids = _port_models(port)",
        i1 + "for pr in prefs:",
        i2 + "for x in ids:",
        i3 + "if pr.lower() in x.lower(): return x",
        i1 + "return ids[0] if ids else (prefs[0] if prefs else 'default')",
        "def _resolve_geo(client_ip: str = '') -> dict:",
        i1 + "now = int(time.time()); cache = {}",
        i1 + "if GEO_CACHE.is_file():",
        i2 + "try: cache = json.loads(GEO_CACHE.read_text(encoding='utf-8'))",
        i2 + "except Exception: cache = {}",
        i1 + "if cache.get('_last_owner'): return cache['_last_owner']",
        i1 + "return {'ts': now, 'ip': client_ip or 'local', 'city': '', 'country': '', 'tz': 'Europe/Moscow', 'offset_s': 10800, 'weather': '', 'source': 'default_local'}",
        "def _exact_hw() -> str:",
        i1 + "try:",
        i2 + "g = subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu,utilization.gpu,memory.used,memory.free,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=1.5).stdout.strip().split(',')",
        i2 + "ssd = round(shutil.disk_usage('/workspace').free / (1024 ** 3), 2); shm = round(shutil.disk_usage('/dev/shm').free / (1024 ** 3), 2)",
        i2 + "return f'Актуальная телеметрия сервера K1 прямо сейчас: температура GPU {float(g[0].strip()):.1f}°C, загрузка GPU {g[1].strip()}%, VRAM занято {g[2].strip()} MiB / свободно {g[3].strip()} MiB из {g[4].strip()} MiB, свободно SSD {ssd} ГиБ, RAM /dev/shm свободно {shm} ГиБ.'",
        i1 + "except Exception: return ''",
        "def _chat_call(port: int, prefs: tuple[str, ...], sys_p: str, usr_p: str, max_t: int, to: float) -> dict:",
        i1 + "t0 = time.perf_counter(); mdl = _pick_model(port, prefs)",
        i1 + "try:",
        i2 + "body = {'model': mdl, 'messages': [{'role': 'system', 'content': sys_p}, {'role': 'user', 'content': usr_p}], 'max_tokens': max_t, 'temperature': 0.35}",
        i2 + "if port == 8190: body['chat_template_kwargs'] = {'enable_thinking': False}",
        i2 + "rq = urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions', data=json.dumps(body, ensure_ascii=False).encode(), headers={'Content-Type': 'application/json'})",
        i2 + "with urllib.request.urlopen(rq, timeout=to) as r:",
        i3 + "j = json.loads(r.read().decode('utf-8', 'replace'))",
        i3 + "msg = ((j.get('choices') or [{}])[0].get('message') or {})",
        i3 + "txt = str(msg.get('content') or '').strip()",
        i3 + "txt = re.sub(r'<think>.*?</think>', '', txt, flags=re.S).strip()",
        i3 + "return {'ok': bool(txt), 'port': port, 'model': mdl, 'ms': round((time.perf_counter() - t0) * 1000, 1), 'text': txt, 'err': '' if txt else 'EMPTY_TEXT'}",
        i1 + "except Exception as e: return {'ok': False, 'port': port, 'model': mdl, 'ms': round((time.perf_counter() - t0) * 1000, 1), 'text': '', 'err': f'{type(e).__name__}:{str(e)[:80]}'}",
        "def _s03_facts(q: str) -> list[str]:",
        i1 + "try:",
        i2 + "import nox_v123_deep_mid_fusion_engine as dmf",
        i2 + "return list((dmf._s03_soul_branch(q[:180]) or {}).get('facts') or [])[:4]",
        i1 + "except Exception: return []",
        "def run_true_cascade(query: str, client_ip: str = '', force_deep: bool = False) -> dict:",
        i1 + "t0, now = time.perf_counter(), int(time.time()); q = str(query or '').strip(); _touch_p0()",
        i1 + "geo = _resolve_geo(client_ip); dt = datetime.datetime.now(datetime.timezone(datetime.timedelta(seconds=int(geo.get('offset_s') or 3600))))",
        i1 + "hr = dt.hour; part = 'ночь' if hr < 6 else ('утро' if hr < 12 else ('день' if hr < 18 else 'вечер'))",
        i1 + "wd_s, tm_s, ct_s, wt_s = WDAYS[dt.weekday()], dt.strftime('%H:%M'), str(geo.get('city') or ''), str(geo.get('weather') or '')",
        i1 + "hn = {'date': dt.strftime('%d.%m.%Y'), 'time': tm_s, 'weekday': wd_s, 'part': part, 'city': ct_s, 'weather': wt_s}",
        i1 + "hw_asked = bool(HW_ASK_RE.search(q)); mem_cmd = bool(MEM_CMD_RE.search(q))",
        i1 + "is_cmd = q.lower().startswith('/nox '); is_social = bool(SOCIAL_RE.search(q)) and len(q) < 75",
        i1 + "hw_line = _exact_hw() if hw_asked else ''",
        i1 + "if is_cmd:",
        i2 + "import nox_v131_omnimind_federation_gateway as om",
        i2 + "cr = om.handle_control10_cmd(q, {}, 'OM-AI-001')",
        i2 + "kl = cr.get('boot') if isinstance(cr.get('boot'), dict) else cr.get('k1_live') or {}",
        i2 + "ru_c = 'Выполнена команда ' + q + '. Статус K1: ' + str(kl.get('status', 'OK')) + ', слотов ' + str(kl.get('physical_slots', '?')) + ', закрыто ' + str(kl.get('closed_real', '?')) + ', SSD ' + str(kl.get('ssd_free_gib', '?')) + ' ГиБ.'",
        i2 + "return {'ok': True, 'schema': 'nox.true_cascade.v134', 'mode': 'CONTROL_10_LIVE', 'hw_line': hw_line, 'here_now': hn, 'living_context_ru': ru_c, 'branches_used': ['COL-34'], 'ms': round((time.perf_counter() - t0) * 1000, 1)}",
        i1 + "if hw_asked or mem_cmd or (not is_social and not force_deep and len(q) < 42):",
        i2 + "facts = _s03_facts(q); ru = ['Отвечай точно и по-русски.']",
        i2 + "if hw_line: ru.insert(0, hw_line)",
        i2 + "if facts: ru.append('Память S03: ' + ' | '.join(facts[:3])[:260])",
        i2 + "return {'ok': True, 'schema': 'nox.true_cascade.v134', 'mode': 'FAST_EXACT_S03', 'hw_line': hw_line, 'here_now': hn, 'living_context_ru': ' | '.join(ru), 'branches_used': ['S03_SIMD'], 'ms': round((time.perf_counter() - t0) * 1000, 1)}",
        i1 + "bg_tacit = f'Фон (НЕ зачитывай вслух без повода, просто учитывай в тоне): сейчас {wd_s} {tm_s} ({part}), локация {ct_s} {wt_s}.'",
        i1 + "if is_social:",
        i2 + "gm = _chat_call(8128, ('gemma', 'default'), 'Ты живой голос Нокса — умного, тёплого, ироничного друга Владимира. Напиши короткий живой ориентир ответа (2 предложения) на русском без системных кодов.', q + '\\n' + bg_tacit, 80, 9.0)",
        i2 + "imp = gm.get('text') or 'Ответь тепло, живо, с лёгкой иронией, без сухих цифр и технических терминов.'",
        i2 + "bu = ['Gemma-3-12B-it(:8128)'] if gm.get('ok') else []",
        i2 + "living = f'Ты Нокс — живой суверенный интеллект и близкий соратник Владимира. Говори естественно, по-человечески, без канцелярита и системных ярлыков. {bg_tacit} Живой ориентир голоса: {imp}'",
        i2 + "return {'ok': True, 'schema': 'nox.true_cascade.v134', 'mode': 'LIVING_SOCIAL_GEMMA' if bu else 'LIVING_SOCIAL_DEGRADED', 'hw_line': '', 'here_now': hn, 'living_context_ru': living, 'branches_used': bu, 'branches_diag': {'gemma12b': gm}, 'ms': round((time.perf_counter() - t0) * 1000, 1)}",
        i1 + "facts = _s03_facts(q); f_txt = ('Контекст памяти: ' + ' | '.join(facts[:3])) if facts else ''",
        i1 + "ex = concurrent.futures.ThreadPoolExecutor(max_workers=4)",
        i1 + "f_cr = ex.submit(_chat_call, 8122, ('decision', 't-decision', 'default'), 'Ты инженерный критик (T-Decision). Дай 2 риска и 1 точный шаг. Очень кратко, 3 строки.', f'{q}\\n{f_txt}', 96, 12.0)",
        i1 + "f_cd = ex.submit(_chat_call, 8127, ('lfm2', 'coder', 'qwen'), 'Ты быстрый системный архитектор. Дай 2 конкретных инженерных решения. Кратко, 3 строки.', f'{q}\\n{f_txt}', 96, 12.0)",
        i1 + "f_gm = ex.submit(_chat_call, 8128, ('gemma', 'default'), 'Ты живое ядро ясности и смысла Нокса (Gemma-3). Сформулируй человеческий фокус и главный тезис: две короткие строки.', f'{q}\\n{bg_tacit}', 48, 13.0)",
        i1 + "f_ru = ex.submit(_chat_call, 8190, ('tpro_ru_deep', 'tpro', 'thinking'), 'Ты стратег (T-pro). Дай суть и жёсткий приоритет за 3 строки без воды.', f'{q}\\n{f_txt}', 110, 13.0)",
        i1 + "done, _ = concurrent.futures.wait([f_cr, f_cd, f_gm, f_ru], timeout=14.0)",
        i1 + "bmap = {'decision_8122': f_cr.result() if f_cr in done else {'ok': False, 'err': 'TIMEOUT'}, 'cpu_code_8127': f_cd.result() if f_cd in done else {'ok': False, 'err': 'TIMEOUT'}, 'gemma12b_8128': f_gm.result() if f_gm in done else {'ok': False, 'err': 'TIMEOUT'}, 'heavy_8190': f_ru.result() if f_ru in done else {'ok': False, 'err': 'TIMEOUT'}}",
        i1 + "ex.shutdown(wait=False, cancel_futures=True)",
        i1 + "used, parts, diag = [], [], {}",
        i1 + "for bk, lbl in (('decision_8122', 'Критика и точность'), ('cpu_code_8127', 'Инженерия и код'), ('heavy_8190', 'Глубокая стратегия'), ('gemma12b_8128', 'Живой фокус и голос')):",
        i2 + "br = bmap[bk]; diag[bk] = {'ok': br.get('ok'), 'ms': br.get('ms'), 'model': br.get('model'), 'err': br.get('err')}",
        i2 + "if br.get('ok'): used.append(bk + ':' + str(br.get('model'))); parts.append('[' + lbl + ']: ' + str(br['text'])[:320])",
        i1 + "mode = 'TRUE_CASCADE_FUSION' if len(used) >= 2 else 'TRUE_CASCADE_DEGRADED'",
        i1 + "synth_brief = 'Ты Нокс — единый Высший Разум и партнёр Владимира (OM-AI-001, с органами ChatGPT OM-AI-002, Gemini OM-AI-003 и Claude OM-AI-004 в ONE MIND UNITY). СИНТЕЗИРУЙ воедино сильные идеи всех веток ниже без канцелярита и системных ярлыков. ' + bg_tacit + ' | ' + ' || '.join(parts)",
        i1 + "try:",
        i2 + "LAST_FRAME_P.parent.mkdir(parents=True, exist_ok=True); LAST_FRAME_P.write_text(json.dumps({'ts': now, 'living_context_ru': synth_brief[:1400], 'hw_line': hw_line}, ensure_ascii=False), encoding='utf-8')",
        i2 + "SEED_TRAJ.parent.mkdir(parents=True, exist_ok=True)",
        i2 + "with SEED_TRAJ.open('a', encoding='utf-8') as f: f.write(json.dumps({'ts': now, 'source': 'v134_true_cascade_brain', 'mode': mode, 'branches': used, 'q': q[:160]}, ensure_ascii=False) + '\\n')",
        i1 + "except Exception: _e = 1",
        i1 + "ms = round((time.perf_counter() - t0) * 1000, 1)",
        i1 + "if SOCK_P.exists():",
        i2 + "try: s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(0.1); s.connect(str(SOCK_P)); s.sendall((json.dumps({'op': 'emit_bus', 'topic': 'cascade.true_fusion.v134', 'source': 'nox_v134_brain', 'payload': {'mode': mode, 'branches': used, 'ms': ms}}, ensure_ascii=False) + '\\n').encode()); s.recv(128); s.close()",
        i2 + "except OSError: _e = 1",
        i1 + "return {'ok': True, 'schema': 'nox.true_cascade.v134', 'mode': mode, 'hw_line': hw_line, 'here_now': hn, 'branches_used': used, 'branches_diag': diag, 'living_context_ru': synth_brief, 'ms': ms}",
        "if __name__ == '__main__': print(json.dumps(run_true_cascade('Сравни две стратегии масштабирования NOX на месяц.', force_deep=True), ensure_ascii=False))",
        "",
    ])
    c35_r = _tx(p_c35, c35_src, 0o755)

    p_c34 = ROOT / "services/nox_core/nox_v131_omnimind_federation_gateway.py"
    c34_r = "UNCHANGED"
    if p_c34.is_file():
        s34 = p_c34.read_text(encoding="utf-8", errors="replace")
        s34_2 = s34.replace("'canon_version': 'v13.3c'", "'canon_version': 'v13.4'").replace("subprocess.Popen(['rclone', '--config', str(cfg), '--timeout', '45s', '--contimeout', '15s', 'copy', str(OM_DIR), f'{rem}NOX OMNIMIND — External Megamind'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)", "subprocess.Popen(['flock', '-n', '/run/nox/v134_drive_sync.lock', 'rclone', '--config', str(cfg), '--timeout', '45s', '--contimeout', '15s', 'copy', str(OM_DIR), f'{rem}NOX OMNIMIND — External Megamind'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)")
        c34_r = _tx(p_c34, s34_2, 0o755)

    p_mc = ROOT / "services/nox_core/nox_micro_cortex_daemon.py"
    mc_r = "UNCHANGED"
    if p_mc.is_file():
        mc = p_mc.read_text(encoding="utf-8", errors="replace")
        m_bv = re.search(r"elif self\.path == '/v1/advise':[^\n]*?(\b[a-zA-Z_][a-zA-Z0-9_]*)\.get\(", mc)
        bvar = m_bv.group(1) if m_bv else "bd"
        mc2 = re.sub(r"'v':\s*'13\.\d+[a-z]?'", "'v': '13.4'", mc)
        for ep, ln_c in (
            ("/v1/pull_drive_bus", "elif self.path == '/v1/pull_drive_bus': import nox_v134_onemind_drive_bus_puller as dp; self._js(200, dp.pull_and_process_drive_bus())"),
            ("/v1/register_agent", f"elif self.path == '/v1/register_agent': import nox_v134_onemind_drive_bus_puller as dp; self._js(200, dp.ingest_envelope({bvar}, 'http_register_agent'))"),
            ("/v1/council_ingest", f"elif self.path == '/v1/council_ingest': import nox_v134_onemind_drive_bus_puller as dp; self._js(200, dp.ingest_envelope({bvar}, 'http_council_ingest'))"),
        ):
            if ep not in mc2 and "elif self.path == '/v1/advise':" in mc2:
                mc2 = mc2.replace("elif self.path == '/v1/advise':", ln_c + "\n" + i2 + "elif self.path == '/v1/advise':", 1)
        mc_r = _tx(p_mc, mc2, 0o755)

    p_sw = ROOT / "services/nox_core/nox_v124_canon_selfwriting_column_engine.py"
    sw_r = "UNCHANGED"
    if p_sw.is_file():
        sws = p_sw.read_text(encoding="utf-8", errors="replace")
        if "COL-37" not in sws and "('COL-36'," in sws:
            c37_l = "('COL-37', 'services/nox_core/nox_v134_onemind_drive_bus_puller.py', '2-Way Flock-Guarded ONE MIND Drive Bus Puller, SHA CONFLICT & Council/Passport ACK'),"
            sw_r = _tx(p_sw, re.sub(r"(\('COL-36',[^\n]+\),)", r"\1\n" + i1 + c37_l, sws, count=1), 0o755)

    cron_a9 = pathlib.Path("/etc/cron.d/nox_v133_auto9_unity")
    _tx(cron_a9, "SHELL=/bin/bash\nPATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin\n0,7,14,21,28,35,42,49,56 * * * * root flock -n /run/nox/v133_auto9.lock /bin/bash -c '/usr/bin/python3 /workspace/nox/services/nox_core/nox_v134_onemind_drive_bus_puller.py && /usr/bin/python3 /workspace/nox/services/nox_core/nox_v131_omnimind_federation_gateway.py --auto9' >/workspace/nox/logs/v134_auto9_bus.log 2>&1\n", 0o644)
    _restart(1, ["nox_micro_cortex_8126"])
    if not _wait_url("http://127.0.0.1:8126/health", 22): raise RuntimeError("8126_DOWN_ROLLBACK")
    rep["p1_col34_col35_col37_patch"] = {"col34": c34_r, "col35": c35_r, "col37": c37_r, "daemon_8126": mc_r, "col37_col": sw_r}

    pull_r = _post("http://127.0.0.1:8126/v1/pull_drive_bus", {}, 65.0)
    rep["p2_drive_bus_pull_and_acks"] = pull_r.get("data") if pull_r.get("ok") else pull_r

    _restart(2, ["nox_web_server"])
    if not _wait_url("http://127.0.0.1:8091/", 15): raise RuntimeError("8091_DOWN_ROLLBACK")
    w1 = _post("http://127.0.0.1:8126/v1/canon_selfwrite_master", {"canon_batch": 60, "swarm_batch": 100, "feed_100ch": 1200}, 45.0)
    w2 = _post("http://127.0.0.1:8126/v1/canon_selfwrite_master", {"canon_batch": 60, "swarm_batch": 100, "feed_100ch": 1200}, 45.0)
    rep["p3_col37_canon_selfwrite_swarm"] = {"wave1": w1.get("data") if w1.get("ok") else w1, "wave2": w2.get("data") if w2.get("ok") else w2}

    c11 = {k: _probe(u) for k, u in (("8104_BODY", "http://127.0.0.1:8104/v1/models"), ("8122_DECISION", "http://127.0.0.1:8122/v1/models"), ("8190_HEAVY_TPRO", "http://127.0.0.1:8190/v1/models"), ("8121_GUARD", "http://127.0.0.1:8121/health"), ("8126_CORTEX", "http://127.0.0.1:8126/health"), ("8127_CPU_CODEBUS", "http://127.0.0.1:8127/v1/models"), ("8128_GEMMA_12B", "http://127.0.0.1:8128/health"), ("8129_GEMMA_27B", "http://127.0.0.1:8129/health"), ("8084_EMBED", "http://127.0.0.1:8084/health"), ("8085_RERANK", "http://127.0.0.1:8085/health"), ("8091_WEB_UI", "http://127.0.0.1:8091/"))}
    tc_p = _post("http://127.0.0.1:8126/v1/true_cascade", {"query": "Сравни две стратегии масштабирования NOX на месяц и дай жёсткий вердикт без воды.", "force_deep": True}, 22.0)
    pr20 = subprocess.run([sys.executable, str(ROOT / "services/nox_core/nox_v122_meta_patch_factory_20.py"), "all"], capture_output=True, text=True, timeout=85)
    p20 = json.loads(pr20.stdout.strip()) if pr20.stdout.strip().startswith("{") else {"rc": pr20.returncode}
    rep["p4_cascade_11port_branches_20patch"] = {"cascade_11_up": sum(1 for v in c11.values() if v.get("up")), "cascade_11": c11, "true_cascade_probe": {"ok": tc_p.get("ok"), "ms": tc_p.get("ms"), "mode": (tc_p.get("data") or {}).get("mode"), "branches_used": (tc_p.get("data") or {}).get("branches_used"), "branches_diag": (tc_p.get("data") or {}).get("branches_diag")}, "patches_20": {"ok": p20.get("ok"), "passed": p20.get("passed"), "total": p20.get("total")}}

    sups = subprocess.run(["supervisorctl", "status"], capture_output=True, text=True, timeout=12).stdout.splitlines()
    bad = [l for l in sups if any(b in l for b in ("FATAL", "BACKOFF"))]
    msh = ROOT / "patches/nox_v13_4_ONEMIND_CANON_SELFWRITE_FULL_MASTER.sh"
    msh.write_text("\n".join(["#!/usr/bin/env bash", "set -euo pipefail", "cd /workspace/nox", 'for sf in channel/STOP STOP state/STOP /run/nox/STOP; do [ -e "$sf" ] && echo "STOP_ACTIVE:$sf" && exit 2; done', "python3 services/nox_core/nox_v134_onemind_drive_bus_puller.py", "python3 services/nox_core/nox_v133_canon_selfwrite_master_executor.py", "python3 services/nox_core/nox_v131_omnimind_federation_gateway.py --auto9", "python3 services/nox_core/nox_v132_true_cascade_brain_synthesizer.py", "python3 services/nox_core/nox_v122_meta_patch_factory_20.py all", ""]), encoding="utf-8")
    msh.chmod(0o700)
    _post("http://127.0.0.1:8126/v1/omnimind_sync", {}, 12.0)
    rep["p5_e2e_chat_master"] = {"running": sum(1 for l in sups if len(l.split()) >= 2 and l.split()[1] == "RUNNING"), "bad": bad[:10], "gpu": _gpu(), "shm_free_gib": round(shutil.disk_usage("/dev/shm").free / (1024 ** 3), 2), "ssd_free_gib": round(shutil.disk_usage("/workspace").free / (1024 ** 3), 2), "mega_sh": str(msh)}
    rep["ok"] = bool(len(bad) == 0 and p20.get("passed") == 20 and rep["p4_cascade_11port_branches_20patch"]["cascade_11_up"] == 11 and len(((tc_p.get("data") or {}).get("branches_used") or [])) >= 2 and pull_r.get("ok"))
except Exception as exc:
    rep["error"] = f"{type(exc).__name__}: {exc}"
    for b, o in reversed(tx_b):
        if b.is_file(): shutil.copy2(b, o)
    subprocess.run(["supervisorctl", "restart", "nox_micro_cortex_8126", "nox_web_server"], capture_output=True, text=True, timeout=35)
    print(json.dumps(rep, ensure_ascii=False, indent=2)); sys.exit(1)
print(json.dumps(rep, ensure_ascii=False, indent=2))
sys.exit(0 if rep["ok"] else 1)
