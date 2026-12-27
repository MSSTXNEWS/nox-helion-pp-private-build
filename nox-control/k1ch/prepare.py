"""Read-only over downloaded code: verify, unpack archives, write install manifests. Installs and runs nothing."""
import csv, json, os, subprocess, tarfile, zipfile, time
from pathlib import Path
N = Path('/workspace/nox'); R = N/'ready'; U = R/'unpacked'; U.mkdir(exist_ok=True)
lic = {}
CAT = R/'catalog.tsv'
if CAT.exists():
    for x in csv.DictReader(open(CAT), delimiter='\t', quoting=csv.QUOTE_NONE): lic[x['repo']] = (x['category'], x['license'])
CH = {'Кодинг-агенты':'TASK','Агенты и рой':'COUNCIL','Самоулучшение и эволюция':'PATCH','Память и знания':'MEMORY','Ускорение инференса':'CONTEXT',
      'Инструменты и MCP':'TASK','Изоляция и защита':'GUARD','Качество и наблюдение':'EVIDENCE','Рассуждение и планирование':'COGNITION','Шина и очереди':'CONTROL','Голос и зрение':'WORLD'}
def kind(d):
    for f, k, cmd in (('pyproject.toml','python','uv venv {v} && uv pip install -p {v} {d}'), ('setup.py','python','uv venv {v} && uv pip install -p {v} {d}'),
                      ('package.json','node','npm ci --prefix {d}'), ('Cargo.toml','rust','cargo build --release --manifest-path {d}/Cargo.toml'),
                      ('go.mod','go','go -C {d} build ./...'), ('CMakeLists.txt','cpp','cmake -S {d} -B {d}/build && cmake --build {d}/build'),
                      ('requirements.txt','python-req','uv venv {v} && uv pip install -p {v} -r {d}/requirements.txt'), ('SKILL.md','skill','')):
        if (d/f).is_file(): return k, cmd
    return 'other', ''
rows, bad = [], []
for d in sorted((R/'repos').iterdir()):
    r = d.name.replace('__', '/', 1)
    h = subprocess.run(['git', '-C', str(d), 'rev-parse', 'HEAD'], capture_output=True, text=True)
    if h.returncode: bad.append(r); continue
    k, cmd = kind(d); cat, l = lic.get(r, ('донор', '?'))
    rows.append([r, cat, CH.get(cat, 'MACRO'), k, h.stdout.strip(), l, cmd.format(d=d, v=R/'venvs'/d.name), 'PREPARED'])
with open(R/'INSTALL.tsv', 'w') as f:
    f.write('repo\tcategory\tbus_channel\ttype\tcommit\tlicense\tinstall_cmd\tstatus\n')
    for x in rows: f.write('\t'.join(x) + '\n')
un, fail = 0, []
for src in (N/'pkg', N/'vendor'/'drive_2026-11-23'):
    for a in sorted(src.rglob('*')) if src.exists() else []:
        if not a.name.endswith(('.tar.gz', '.tgz', '.zip')): continue
        out = U/a.name.rsplit('.', 2 if a.name.endswith('.tar.gz') else 1)[0]
        if out.exists(): continue
        try:
            if a.suffix == '.zip':
                with zipfile.ZipFile(a) as z: z.extractall(out)
            else:
                with tarfile.open(a) as t: t.extractall(out, filter='data')
            un += 1
        except Exception as e: fail.append(f'{a.name}: {e}'[:120])
m = []
g = N/'state'/'go_final'
for name in ('lock.tsv', 'adopted.tsv', 'unused.tsv'):
    p = g/name
    if not p.exists(): continue
    for line in p.read_text().splitlines():
        c = line.split('\t')
        if name == 'lock.tsv': m.append(['ROLE_DOWNLOADED', c[0], c[1] if len(c) > 1 else '', 'sha256 OK'])
        elif name == 'adopted.tsv': m.append(['ROLE_ADOPTED' if c[-1] != 'MISSING' else 'ROLE_FROM_LOCK', c[0], c[1] if len(c) > 1 else '', c[-1]])
        elif c[0].lower().endswith('.gguf'): m.append(['SPARE', Path(c[0]).stem, c[0], 'k1_specialists.py'])
with open(R/'MODELS.tsv', 'w') as f:
    f.write('group\tname\tpath_or_repo\tstate\n')
    for x in m: f.write('\t'.join(x) + '\n')
s = {'repos': len(rows), 'broken': len(bad), 'unpacked': un, 'unpack_failed': fail[:5], 'models': len(m), 'spare': sum(x[0] == 'SPARE' for x in m),
     'types': {k: sum(x[3] == k for x in rows) for k in sorted({x[3] for x in rows})}, 'at': time.strftime('%T', time.gmtime())}
(R/'SUMMARY.json').write_text(json.dumps(s, ensure_ascii=False)); print(s)
