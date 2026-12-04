#!/usr/bin/env python3
"""Линтер контракта NDJSON-потока /api/turn (форма снята с deploy/serve_web_8080.sh). Используется record-ndjson.py, tests/run.py (все фикстуры) и e2e --real.
Контракт: {"t":"meta","cid","turn","model","rid"} → {"t":"delta","text"}* [+ level/…] → ({"t":"error","error"})? → {"t":"done","status":"ok|error|cancelled|stopped",…}.
  python3 tools/ndjson_lint.py tests/fixtures/*.ndjson          exit 1 при ошибках (предупреждения — только печать)"""
import json, re, sys
KNOWN = {'meta', 'delta', 'level', 'error', 'done'}
FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})', re.M)

def lint(frames):
    """→ (errors:[str], warnings:[str], stats:dict)"""
    E, W = [], []; st = {'frames': len(frames), 'deltas': 0, 'chars': 0, 'kinds': []}
    if not frames: return ['пустой поток'], W, st
    for i, f in enumerate(frames):
        if not isinstance(f, dict) or not isinstance(f.get('t'), str): E.append(f'кадр {i}: нет строкового поля "t"'); continue
        if f['t'] not in KNOWN: W.append(f'кадр {i}: неизвестный тип "{f["t"]}" (клиент его игнорирует — проверьте, не новый ли контракт)')
    ts = [f.get('t') for f in frames if isinstance(f, dict)]
    if ts[0] != 'meta': W.append('первый кадр не meta')
    if ts.count('meta') > 1: W.append('несколько meta-кадров')
    if 'done' in ts:
        if ts.index('done') != len(ts) - 1: E.append('кадры после done')
    else: W.append('нет done: поток оборван (клиент покажет «поток оборвался»)')
    text = ''
    for i, f in enumerate(frames):
        if not isinstance(f, dict): continue
        if f.get('t') == 'delta':
            if not isinstance(f.get('text'), str): E.append(f'кадр {i}: delta.text не строка')
            else:
                st['deltas'] += 1; st['chars'] += len(f['text']); text += f['text']
                if not f['text']: W.append(f'кадр {i}: пустая delta')
        if f.get('t') == 'error' and not isinstance(f.get('error'), str): E.append(f'кадр {i}: error.error не строка')
    d = next((f for f in frames if isinstance(f, dict) and f.get('t') == 'done'), None)
    if d is not None:
        if d.get('status') not in ('ok', 'error', 'cancelled', 'stopped', None): W.append(f'done.status="{d.get("status")}" — клиент считает только ok/error/cancelled/stopped')
        if d.get('status') in ('ok', None) and len(FENCE.findall(text)) % 2: W.append('в тексте нечётное число ``` на done=ok: незакрытый блок кода (в UI останется «строится…»)')
        if d.get('status') == 'ok' and not text.strip() and not d.get('final'): W.append('done=ok, но текста нет')
    if '```mermaid' in text: st['kinds'].append('mermaid')
    if '```echarts' in text or '```chart' in text: st['kinds'].append('echarts')
    if re.search(r'^!\[[^\]]*\]\(https?://', text, re.M): st['kinds'].append('photo')
    if re.search(r'^\|.+\|\s*\n\|[\s:|-]+\|', text, re.M): st['kinds'].append('table')
    if re.search(r'^ {0,3}```(?!mermaid|echarts|chart)\w+', text, re.M): st['kinds'].append('code')
    if any(f.get('t') == 'error' for f in frames if isinstance(f, dict)): st['kinds'].append('error')
    if d is not None and d.get('status') in ('cancelled', 'stopped'): st['kinds'].append('stopped')
    return E, W, st

def lint_file(path):
    frames = []; E = []
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line: continue
        try: frames.append(json.loads(line))
        except Exception as e: E.append(f'строка {n}: не JSON ({str(e)[:50]})')
    e, w, s = lint(frames); return E + e, w, s

if __name__ == '__main__':
    bad = 0
    for p in sys.argv[1:]:
        e, w, s = lint_file(p); print(('FAIL ' if e else 'ok   ') + p, s['frames'], 'кадров,', s['chars'], 'симв.', ','.join(s['kinds']) or '-')
        for x in e: print('   ERROR', x)
        for x in w: print('   warn ', x)
        bad += bool(e)
    sys.exit(1 if bad else 0)
