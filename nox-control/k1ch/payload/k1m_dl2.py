#!/usr/bin/env python3
# k1m_dl2 (исполнитель M, K1): изолированный venv_m (НЕ venv_pkg, НЕ боевой).
# 1) onnx-asr / lingua / fastembed — ближайшие доступные версии (канон: 0.13.0 / 2.2.0 / 0.10.0 — в индексе нет).
# 2) smoke-проверка каждого пакета (import + версия) → квитанции rc=0.
# 3) vendor_list.tsv: пути webserve/vendor и полный sha256 tgz (для дизайнера; интеграция в веб НЕ делается).
# apt, json-repair, earth, milkdown-версия — не трогаем (HOLD по решению координатора).
import os, sys, json, subprocess, time, importlib.metadata as md

N = '/workspace/nox'
D = f'{N}/state/k1m'
VM = f'{N}/venv_m'
PY = f'{VM}/bin/python'
PIP = f'{VM}/bin/pip'
REC = open(f'{D}/dl2_receipts.tsv', 'a', buffering=1)
ENV = dict(os.environ)
os.makedirs(D, exist_ok=True)


def rec(*a):
    REC.write('\t'.join(str(x) for x in a) + '\n')


def run(cmd, t=280):
    try:
        p = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=t)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, 'TIMEOUT'


# 1. venv
if not os.path.exists(PY):
    rc, out = run([sys.executable, '-m', 'venv', VM], t=200)
    rec('venv', 'venv_m', 'create', f'rc={rc}', out.strip()[-120:])
    if rc != 0:
        sys.exit(1)
else:
    rec('venv', 'venv_m', 'exists', 'rc=0')

# 2. установка ближайших версий (без пинов; фиксируем фактическую)
WANT = {
    'onnx-asr': ('0.13.0', 'onnx-asr'),
    'lingua-language-detector': ('2.2.0', 'lingua-language-detector'),
    'fastembed': ('0.10.0', 'fastembed'),
}
for pkg, (canon, _) in WANT.items():
    rc, out = run([PIP, 'install', '-q', '--disable-pip-version-check', pkg], t=280)
    tail = out.strip().splitlines()[-1][:160] if out.strip() else ''
    rec('install', pkg, f'canon={canon}', f'rc={rc}', tail)

# 3. smoke: import + версия (metadata), по одному процессу
SMOKE = {
    'onnx-asr': ('onnx_asr', 'onnx-asr'),
    'lingua-language-detector': ('lingua', 'lingua-language-detector'),
    'fastembed': ('fastembed', 'fastembed'),
}
ver_info = {}
for pkg, (mod, dist) in SMOKE.items():
    code = (
        f"import importlib.metadata as m, {mod} as x;"
        f"print('{dist}', m.version('{dist}'), 'import_ok')"
    )
    rc, out = run([PY, '-c', code], t=120)
    line = out.strip().splitlines()[-1] if out.strip() else ''
    ok = rc == 0 and 'import_ok' in line
    got = line.split()[1] if ok else 'NA'
    canon = WANT[pkg][0]
    diff = 'совпадает с каноном' if got == canon else f'версия отличается от канона: было {canon}, стало {got}'
    rec('smoke', pkg, f'rc={rc}', 'OK' if ok else 'FAIL', f'стало={got}', diff, line[:120] if not ok else '')
    ver_info[pkg] = {'rc': rc, 'ok': ok, 'got': got, 'canon': canon}

rc, out = run([PIP, 'check'], t=120)
rec('pipcheck', 'venv_m', f'rc={rc}', out.strip().splitlines()[-1][:200] if out.strip() else 'ok')

# 4. vendor_list: npm-распаковки с полным sha tgz (из wave1_summary.json)
summ = json.load(open(f'{D}/wave1_summary.json'))
with open(f'{D}/vendor_list.tsv', 'w') as f:
    f.write('id\tspec\tstatus\tversion\tvendor_path\ttgz_sha256\tpin\n')
    for r in summ['npm']:
        f.write(f"{r['id']}\t{r['spec']}\t{r['status']}\t{r['version']}\t{r['dest']}\t{r['tgz_sha256']}\t{r['pin']}\n")
rec('vendor_list', f"rows={len(summ['npm'])}", f'file={D}/vendor_list.tsv', 'rc=0')

with open(f'{D}/dl2_summary.json', 'w') as f:
    json.dump({'smoke': ver_info, 'finished': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, f, ensure_ascii=False, indent=1)
rec('DONE', 'dl2')
