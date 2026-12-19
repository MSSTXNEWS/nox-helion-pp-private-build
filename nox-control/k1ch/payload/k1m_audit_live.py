#!/usr/bin/env python3
# k1m_audit_live (исполнитель M, K1): живой аудит 16 задач с «Кто = M» из NOX_ДЕТАЛИЗАЦИЯ_K1_19-12.
# Читать можно всё; запись только в state/audit_live/. Без установок и без изменения сервисов.
# Выход: state/audit_live/M.tsv — ID | команда | rc | факт | sha/readback | не хватает | вердикт
import os, sys, json, subprocess, hashlib, time, csv, glob, importlib.metadata as md

N = '/workspace/nox'
OUT = f'{N}/state/audit_live'
os.makedirs(OUT, exist_ok=True)
TSV = open(f'{OUT}/M.tsv', 'w', encoding='utf-8', buffering=1)
TSV.write('ID\tкоманда\trc\tфакт\tsha/readback\tне_хватает\tвердикт\n')
PYS = {'pkg': f'{N}/venv_pkg/bin/python', 'm': f'{N}/venv_m/bin/python'}
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')


def cut(s, n=150):
    return ' '.join(str(s).split())[:n]


def sh(cmd, t=120):
    try:
        p = subprocess.run(['nice', '-n', '19', 'bash', '-c', cmd], capture_output=True, text=True, timeout=t, env=ENV)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, 'TIMEOUT'


def emit(i, cmd, rc, fact, sha, missing, verdict):
    TSV.write('\t'.join(cut(x, 400) for x in [i, cmd, rc, fact, sha, missing, verdict]) + '\n')


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()[:16]


# ---------- MEM-006..017: smoke импорта + readback METADATA ----------
MEM = {
    'MEM-006': [('sqlite-vec', 'sqlite_vec')],
    'MEM-007': [('trafilatura', 'trafilatura')],
    'MEM-008': [('markitdown', 'markitdown')],
    'MEM-009': [('ddgs', 'ddgs')],
    'MEM-010': [('flashrank', 'flashrank')],
    'MEM-011': [('bm25s', 'bm25s')],
    'MEM-012': [('fastembed', 'fastembed')],
    'MEM-013': [('model2vec', 'model2vec')],
    'MEM-014': [('docling', 'docling')],
    'MEM-015': [('lightrag-hku', 'lightrag')],
    'MEM-016': [('mem0ai', 'mem0'), ('letta', 'letta'), ('graphiti-core', 'graphiti_core'), ('smolagents', 'smolagents')],
    'MEM-017': [('usearch', 'usearch'), ('duckdb', 'duckdb'), ('lancedb', 'lancedb')],
}

for tid, pkgs in MEM.items():
    ok_n = 0
    facts = []
    shas = []
    cmds = []
    for dist, mod in pkgs:
        cmd = f'import importlib.metadata as m,importlib; {mod}; print(m.version("{dist}"))'
        got = None
        for venv in ('pkg', 'm'):
            py = PYS[venv]
            if not os.path.exists(py):
                continue
            rc, out = sh(f'{py} -I -c \'{cmd}\'', t=120)
            if rc == 0:
                got = (venv, out.strip().splitlines()[-1] if out.strip() else '?')
                break
        cmds.append(f'{dist}/{mod}')
        if got:
            ok_n += 1
            # readback: sha16 от METADATA установленного дистрибутива (тем же python, что импортировал)
            py = PYS[got[0]]
            rc2, rb = sh(f'{py} -I -c \'import importlib.metadata as m,hashlib;d=m.distribution("{dist}");print(hashlib.sha256(d.read_text("METADATA").encode()).hexdigest()[:16])\'', t=60)
            sha_v = rb.strip().splitlines()[-1] if rc2 == 0 and rb.strip() else 'NA'
            facts.append(f'{dist} {got[1]} ({got[0]}) import_ok')
            shas.append(f'{dist}:{sha_v}')
        else:
            facts.append(f'{dist} import_FAIL_or_missing')
    n = len(pkgs)
    verdict = 'ЧАСТИЧНО' if ok_n == n else ('ЧАСТИЧНО' if ok_n > 0 else 'НЕТ')
    missing = ('решение «подключить/нет» не записано на K1 (нет файла решения); ' +
               ('мини-тест не запущен' if n == 1 else f'импорт не прошёл у {n - ok_n}/{n}'))
    emit(tid, 'python -I import+version (venv_pkg|venv_m) ' + ','.join(cmds), 0 if ok_n == n else 1,
         '; '.join(facts), ','.join(shas) or 'нет', missing, verdict)

# ---------- SELF-019: OpenEvolve/DGM ----------
rc, out = sh(f'ls {N}/state/k1x_dl 2>/dev/null | grep -iE "evolv|dgm" ; {PYS["pkg"]} -I -c \'import importlib.metadata as m\nfor d in ["openevolve","dgm"]:\n  try: print(d, m.version(d))\n  except Exception: print(d, "NOT_INSTALLED")\' ; {PYS["pkg"]} -V', t=60)
import re
evo_inst = bool(re.search(r'^(openevolve|dgm) \d', out, re.M))
emit('SELF-019', 'ls state/k1x_dl|grep evolv/dgm; importlib version openevolve,dgm; venv_pkg python -V', rc, cut(out.replace(chr(10), ' ; ')), 'нет', 'нет конфига OpenEvolve/DGM и нет запуска на тестовой цели; OpenHands требует Python ≥3.12',
     'ЧАСТИЧНО' if evo_inst else 'НЕТ')

# ---------- DSK-008: дубли версий в vendor, размер, df ----------
rc, out = sh(f'cd {N}/webserve/vendor && du -sm . | cut -f1 && ls | sed -E "s/@[^@]*$//" | sort | uniq -d | head -20; ls | grep -c @; ls */SHA256SUMS 2>/dev/null | wc -l; df -h {N} | tail -1', t=120)
dups = [l for l in out.splitlines()[1:] if l.strip() and not l.strip().isdigit() and '/' not in l and 'Filesystem' not in l]
emit('DSK-008', 'du -sm webserve/vendor; uniq -d (базовые имена); count SHA256SUMS; df', rc, cut(out.replace(chr(10), ' | '), 150),
     'см. факт', 'дубликаты версий: ' + (', '.join(dups)[:90] or 'не найдено (проверка по базовому имени)') + '; SHA256SUMS по всем каталогам не подтверждена',
     'ЧАСТИЧНО' if rc == 0 else 'НЕТ')

# ---------- PAS-028: 12 позиций ниже канона ----------
rc, out = sh(f'ls {N}/state/k1x_audit/ 2>/dev/null | head -30; grep -l "ВЕРСИЯ_НИЖЕ_КАНОНА" {N}/state/k1x_audit/*.csv 2>/dev/null | head -3; grep -c "ВЕРСИЯ_НИЖЕ_КАНОНА" {N}/state/k1x_audit/audit_300.csv 2>/dev/null', t=60)
cnt = out.strip().splitlines()[-1] if out.strip() else '?'
emit('PAS-028', 'ls state/k1x_audit; grep -c ВЕРСИЯ_НИЖЕ_КАНОНА audit_300.csv', rc, cut(f'count={cnt}; ' + out.replace(chr(10), ' ')),
     'sha не считан', 'список есть в CSV (' + cnt + ' строк), но статус «обновить/проверить» и причины по каждой не записаны на K1',
     'ЧАСТИЧНО' if cnt.isdigit() and int(cnt) > 0 else 'НЕТ')

# ---------- PAS-029: json-repair против пина llm-guard ----------
rc, out = sh(f'{PYS["pkg"]} -I -c \'import importlib.metadata as m;print(m.version("json-repair"), m.version("llm-guard"))\'; cat {N}/state/k1x_dl/constraints.txt 2>/dev/null | grep json; ls {N}/state/k1m 2>/dev/null | head; sha256sum {N}/state/k1x_dl/constraints.txt 2>/dev/null | cut -c1-16', t=60)
emit('PAS-029', 'venv_pkg: version json-repair llm-guard; constraints.txt grep json', rc, cut(out.replace(chr(10), ' | ')),
     (out.strip().splitlines()[-1] if out.strip() else 'нет'),
     'решение «оставить 0.44.1» не записано в state (только в Drive-таблице VENV_M); 0.64.10 не проверен dry-run',
     'ЧАСТИЧНО' if rc == 0 else 'НЕТ')

TSV.write(f'# done {time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}\n')
TSV.close()
