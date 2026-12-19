#!/usr/bin/env python3
# k1m_dl1 (исполнитель M, K1): докачка позиций аудита k1x_audit_300_after2.csv.
# npm: pack → распаковка в webserve/vendor/<pkg>@<ver>/ + SHA256SUMS (скрипты пакетов НЕ запускаются).
# pip: только venv_pkg (НЕ боевой), с констрейнтами; json-repair 0.64.10 — только dry-run (HOLD).
# Квитанции: state/k1m/receipts.tsv; итог: state/k1m/wave1_summary.json. PRIN-007: DONE только rc=0 + sha256.
import os, sys, json, hashlib, subprocess, time, glob

N = '/workspace/nox'
D = f'{N}/state/k1m'
W = f'{N}/pkg_web_k1m'
V = f'{N}/webserve/vendor'
PIP = f'{N}/venv_pkg/bin/pip'
PY = f'{N}/venv_pkg/bin/python'
CONSTR = f'{D}/constraints.txt'
NODE_BIN = f'{N}/state/k1x_build/node/bin'
ENV = dict(os.environ, PATH=NODE_BIN + ':' + os.environ.get('PATH', ''))
RESERVE_GIB = 30  # качаем только пока свободно >= 30 ГиБ

for p in (D, W, V, f'{D}/wheels'):
    os.makedirs(p, exist_ok=True)
REC = open(f'{D}/receipts.tsv', 'a', buffering=1)
SUMMARY = {'started': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'npm': [], 'pip': [], 'git': [], 'engines': {}}


def free_gib():
    st = os.statvfs(N)
    return st.f_bavail * st.f_frsize / 2 ** 30


def rec(*a):
    REC.write('\t'.join(str(x) for x in a) + '\n')


def run(cmd, cwd=None, t=240):
    try:
        p = subprocess.run(cmd, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=t)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, 'TIMEOUT'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


# ---------- 1. npm (канон версий из аудита; где канон пуст — latest, помечается) ----------
NPM = [
    ('WEB-015', '@ag-ui/client@1.0.5'),
    ('WEB-016', '@arwes/animated@1.0.0-next.25020502'),
    ('WEB-017', '@arwes/frames@1.0.0-next.25020502'),
    ('WEB-031', '@cosmos.gl/graph@3.6.2'),
    ('WEB-152', 'plyr@3.8.5'),
    ('WEB-148', 'tldraw@5.4.2'),            # версия из реестра (tldraw SDK v5.4.2)
    ('WEB-153', '@milkdown/core'),          # канон пуст → latest (записываю как latest)
    ('WEB-020', 'boardgame.io@0.50.2'),
    ('WEB-018', '@assistant-ui/react@0.15.41'),
    ('WEB-019', '@blocknote/core@0.58.0'),
    ('WEB-051', 'file-type@22.4.0'),
    ('WEB-079', 'masonry-layout@4.2.2'),
    ('WEB-106', '@rive-app/canvas@2.61.0'),
    ('WEB-111', '@shoelace-style/shoelace@2.20.1'),
    ('WEB-121', '@theatre/core@0.7.2'),
    ('WEB-126', '@huggingface/transformers@4.3.2'),
]


def split_spec(spec):
    i = spec.rfind('@')
    if i <= 0:
        return spec, ''
    return spec[:i], spec[i + 1:]


def do_npm(item_id, spec):
    if free_gib() < RESERVE_GIB:
        rec('npm', item_id, spec, 'HOLD', 'disk<30GiB', ''); return
    rc, out = run(['npm', 'pack', spec, '--pack-destination', W, '--json'], cwd=W, t=200)
    if rc != 0:
        rec('npm', item_id, spec, 'FAIL', f'rc={rc}', out[-200:].replace('\n', ' ')); return
    try:
        info = json.loads(out)[0]
    except Exception as e:
        rec('npm', item_id, spec, 'FAIL', 'json', str(e)); return
    tgz = os.path.join(W, info['filename'])
    name, ver = info['name'], info['version']
    want_name, want_ver = split_spec(spec)
    dest = os.path.join(V, name.lstrip('@').replace('/', '__') + '@' + ver)
    if os.path.isdir(dest) and os.path.exists(f'{dest}/SHA256SUMS'):
        status = 'ALREADY'
    else:
        os.makedirs(dest, exist_ok=True)
        rc2, o2 = run(['tar', 'xzf', tgz, '-C', dest, '--strip-components=1', '--no-same-owner', '--no-same-permissions'], t=120)
        if rc2 != 0:
            rec('npm', item_id, spec, 'FAIL', f'tar rc={rc2}', o2[-160:].replace('\n', ' ')); return
        sums = []
        for root, _, files in os.walk(dest):
            for fn in files:
                if fn == 'SHA256SUMS':
                    continue
                fp = os.path.join(root, fn)
                sums.append(f'{sha256(fp)}  {os.path.relpath(fp, dest)}')
        with open(f'{dest}/SHA256SUMS', 'w') as f:
            f.write('\n'.join(sorted(sums)) + '\n')
        status = 'OK'
    tsha = sha256(tgz)
    pinned = 'канон' if (want_ver and want_ver == ver) else ('latest' if not want_ver else f'ВНИМАНИЕ want={want_ver}')
    nfiles = sum(len(f) for _, _, f in os.walk(dest))
    rec('npm', item_id, spec, status, 'rc=0', f'{name}@{ver}', pinned, f'tgz_sha256={tsha[:16]}', f'files={nfiles}', info.get('integrity', '')[:40])
    SUMMARY['npm'].append({'id': item_id, 'spec': spec, 'status': status, 'version': ver, 'tgz_sha256': tsha, 'dest': dest, 'pin': pinned})


for iid, sp in NPM:
    do_npm(iid, sp)


# ---------- 2. pip → только venv_pkg, с констрейнтами ----------
if not os.path.exists(CONSTR):
    with open(CONSTR, 'w') as f:
        f.write('json-repair==0.44.1\n')
else:
    with open(CONSTR) as f:
        if 'json-repair==0.44.1' not in f.read():
            with open(CONSTR, 'a') as g:
                g.write('json-repair==0.44.1\n')

PIP_LIST = [
    ('VOI-005', 'onnx-asr==0.13.0'),
    ('VOI-008', 'lingua-language-detector==2.2.0'),
    ('RAG-005', 'fastembed==0.10.0'),
    ('RAG-006', 'model2vec==0.13.0'),
    ('WEB-068', 'jupyterlite-core'),
    ('WEB-068b', 'jupyterlite-pyodide-kernel'),
]
for iid, sp in PIP_LIST:
    if free_gib() < RESERVE_GIB:
        rec('pip', iid, sp, 'HOLD', 'disk<30GiB'); continue
    rc, out = run([PIP, 'install', '-q', '-c', CONSTR, '--disable-pip-version-check', sp], t=280)
    rc_s, vo = run([PIP, 'show', sp.split('==')[0]], t=30)
    ver = next((l.split(':', 1)[1].strip() for l in vo.splitlines() if l.startswith('Version:')), 'MISSING')
    st = 'OK' if rc == 0 and ver != 'MISSING' else 'FAIL'
    if st == 'OK' and '==' in sp:
        st = 'OK' if ver == sp.split('==')[1] else f'VERSION_MISMATCH({ver})'
    tail = out.strip().splitlines()[-1][:160] if out.strip() else ''
    rec('pip', iid, sp, st, f'rc={rc}', ver, tail)
    SUMMARY['pip'].append({'id': iid, 'spec': sp, 'status': st, 'version': ver})

# json-repair 0.64.10: только dry-run и скачивание колеса; установка НЕ делается (HOLD: пин llm-guard)
rc, out = run([PIP, 'download', '-q', '--no-deps', '-d', f'{D}/wheels', 'json-repair==0.64.10'], t=120)
wheels = glob.glob(f'{D}/wheels/json_repair-0.64.10*')
wsha = sha256(wheels[0]) if wheels else ''
rc2, out2 = run([PIP, 'install', '--dry-run', '-c', CONSTR, 'json-repair==0.64.10'], t=200)
conflict = 'CONFLICT' if rc2 != 0 else 'NO_CONFLICT'
rec('pip', 'SRV-008', 'json-repair==0.64.10', 'HOLD', f'download_rc={rc}', f'dryrun={conflict}', f'wheel_sha256={wsha[:16]}',
    (out2.strip().splitlines() or [''])[-1][:160])
SUMMARY['pip'].append({'id': 'SRV-008', 'spec': 'json-repair==0.64.10', 'status': 'HOLD', 'dryrun': conflict, 'wheel_sha256': wsha})

rc, out = run([PIP, 'check'], t=120)
with open(f'{D}/pip_check.txt', 'w') as f:
    f.write(out)
rec('pip', 'check', '-', 'INFO', f'rc={rc}', out.strip().splitlines()[-1][:160] if out.strip() else 'ok')


# ---------- 3. git/статика ----------
# earth (WEB-042): в каталоге URL пуст; известный k1x-URL (nicklockwood/earth) не найден → HOLD до URL владельца
rec('git', 'WEB-042', 'earth', 'HOLD', 'no_verified_url', 'URL_нужен_владельцу')
SUMMARY['git'].append({'id': 'WEB-042', 'name': 'earth', 'status': 'HOLD', 'reason': 'URL не подтверждён'})
# jupyterlite — см. pip WEB-068 выше


# ---------- 4. движки без GUI (проверка наличия; установка системных пакетов — отдельным шагом) ----------
rc, out = run([PY, '-c', 'import cv2;print(cv2.__version__)'], t=60)
SUMMARY['engines']['OpenCV'] = {'rc': rc, 'out': out.strip()[-80:]}
rec('engine', 'MEG-012', 'OpenCV(headless)', 'OK' if rc == 0 else 'MISSING', f'rc={rc}', out.strip()[-80:])
rc, out = run(['python3', '-c', "import sqlite3;c=sqlite3.connect(':memory:');c.execute('create virtual table t using fts5(x)');print(sqlite3.sqlite_version)"], t=30)
SUMMARY['engines']['SQLite FTS5'] = {'rc': rc, 'out': out.strip()[-80:]}
rec('engine', 'MEG-013', 'SQLite FTS5', 'OK' if rc == 0 else 'FAIL', f'rc={rc}', out.strip()[-80:])
rc, out = run(['bash', '-lc', 'command -v magick >/dev/null && magick -version | head -1 || (command -v convert >/dev/null && convert -version | head -1) || echo NOT_INSTALLED'], t=30)
SUMMARY['engines']['ImageMagick'] = {'out': out.strip()[-120:]}
rec('engine', 'MEG-043', 'ImageMagick', 'PRESENT' if 'NOT_INSTALLED' not in out else 'MISSING', out.strip()[-120:])
rc, out = run(['bash', '-lc', 'command -v vips >/dev/null && vips --version || echo NOT_INSTALLED'], t=30)
SUMMARY['engines']['libvips'] = {'out': out.strip()[-80:]}
rec('engine', 'libvips', 'libvips', 'PRESENT' if 'NOT_INSTALLED' not in out else 'MISSING', out.strip()[-80:])

# GUI-настольные (Blender, GIMP, Krita, Kdenlive, OBS, Audacity, Inkscape, LibreOffice, Gitea, Penpot, Jitsi, Home Assistant)
# НЕ ставятся: кандидат, не нужен на сервере.
for g in ['Blender', 'GIMP', 'Krita', 'Kdenlive', 'OBS Studio', 'Audacity', 'Inkscape', 'LibreOffice', 'Gitea', 'Penpot', 'Jitsi Meet', 'Home Assistant']:
    rec('gui', g, 'NOT_INSTALLED', 'кандидат, не нужен на сервере')

SUMMARY['finished'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
SUMMARY['free_gib_end'] = round(free_gib(), 1)
with open(f'{D}/wave1_summary.json', 'w') as f:
    json.dump(SUMMARY, f, ensure_ascii=False, indent=1)
rec('DONE', 'wave1', f"free_gib={round(free_gib(),1)}")
