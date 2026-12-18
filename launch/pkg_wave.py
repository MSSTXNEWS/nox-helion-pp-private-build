#!/usr/bin/env python3
"""Install pkg/ packages into isolated venv_pkg (Python 3.10 on K1). Order: PyPI binary wheel of the pinned version -> any binary version -> local file.
Only items with hash_match and status OK; npm/tgz/binaries are skipped here (handled by other steps). Receipt: state/pkg_wave_<range>.json. Rollback: rm -rf venv_pkg."""
import json, glob, subprocess, sys, os, time
lo, hi = map(int, sys.argv[1].split('-')); R = '/workspace/nox'; V = R + '/venv_pkg'; rec = []
if not os.path.exists(V + '/bin/python'): subprocess.run(['python3', '-m', 'venv', V], check=True)
PIP = [V + '/bin/pip', 'install', '-q', '--disable-pip-version-check']
def run(a): return subprocess.run(PIP + a, capture_output=True, text=True, timeout=900)
for m in sorted(glob.glob(R + '/pkg/[0-9][0-9][0-9]_*/META.json')):
    d = json.load(open(m)); n = d.get('no', 0); f = d.get('file', '')
    if not (lo <= n <= hi): continue
    if not (f.endswith('.whl') and d.get('hash_match') and d.get('status', 'OK') == 'OK'):
        rec.append({'no': n, 'name': d['name'], 'result': 'skipped_non_wheel_or_hold'}); continue
    r = run(['--only-binary=:all:', f"{d['name']}=={d.get('ver')}"])
    how = 'pypi_pinned'
    if r.returncode: r = run(['--only-binary=:all:', d['name']]); how = 'pypi_any_version'
    if r.returncode: r = run([os.path.dirname(m) + '/' + f]); how = 'local_file'
    rec.append({'no': n, 'name': d['name'], 'ver': d.get('ver'), 'rc': r.returncode, 'how': how, 'tail': (r.stderr or '')[-140:]})
    json.dump({'ts': time.strftime('%FT%TZ'), 'range': sys.argv[1], 'rollback': 'rm -rf ' + V, 'items': rec}, open(R + '/state/pkg_wave_%s.json' % sys.argv[1], 'w'), ensure_ascii=False, indent=1)
print('done', sys.argv[1], sum(1 for x in rec if x.get('rc') == 0), '/', len(rec))
