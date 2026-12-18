import json, os, glob, subprocess, time
from importlib.metadata import version, PackageNotFoundError
F = '/workspace/nox/features'; FV = '/workspace/nox/feature_venv/bin/python'
imp = {r[0]: r for r in json.load(open('/workspace/nox/channel/imptest.json'))} if os.path.exists('/workspace/nox/channel/imptest.json') else {}
mods = [('rag-memory-search', F + '/rag/memory_search.py', ['bm25s', 'sqlite-vec', 'fastembed', 'model2vec', 'flashrank', 'rerankers']),
        ('ingest-loaders', F + '/ingest/loaders.py', ['trafilatura', 'markitdown', 'docling']),
        ('structured-output', F + '/struct/structured.py', ['json-repair', 'outlines', 'instructor']),
        ('pii-filter', F + '/pii/pii_filter.py', ['presidio-analyzer', 'gliner', 'spacy']),
        ('voice-tract', F + '/voice/voice.py', ['faster-whisper', 'onnx-asr', 'sherpa-onnx', 'piper-tts', 'kokoro-onnx']),
        ('diagrams-d2', F + '/diagrams/diagrams.py', []),
        ('role-router', F + '/router/role_router.py', [])]
NOTES = {'rag-memory-search': 'эмбеддинги: HTTP-сервис nox_bge_m3_embed :8082 (bge-m3); lexical bm25s, vec sqlite-vec, rerank flashrank (модель качается при первом вызове); нагрузочных тестов нет',
 'ingest-loaders': 'trafilatura/markitdown активны; docling включается NOX_DOCLING=1 или mode=docling',
 'structured-output': 'instructor через :8200 (JSON mode); живой вызов не тестировался',
 'pii-filter': 'presidio + spaCy en_core_web_sm/ru_core_news_sm установлены; GLiNER веса models/spec/gliner (pytorch_model.bin), загрузка модели не проверялась (без тестов)',
 'voice-tract': 'ASR gigaam-v3 + TTS piper ru_RU-dmitri + VAD silero: файлы на месте; HOLD: whisper (нет model.bin), kokoro (onnx/ пуст); без прогона',
 'diagrams-d2': 'D2 v0.11.0 серверный рендер; mermaid/echarts на клиенте (nox-viz.js)',
 'role-router': 'правила кодом; офлайн-самопроверка ROUTER_SELFTEST OK; привязан к chat_core._p3_direct8104 (выключатель state/chat_roles.off)'}
reg = []
for name, path, deps in mods:
    ok = os.path.exists(path)
    dstat = {d: (imp.get(d, [0, 'UNTESTED'])[1]) for d in deps}
    st = 'adapter_ready' if ok and all(v == 'OK' for v in dstat.values()) else ('HOLD:deps_' + ','.join(k for k, v in dstat.items() if v != 'OK') if ok else 'HOLD:missing_file')
    reg.append({'name': name, 'version': 'adapter-20261218', 'path': path, 'status': st, 'deps': dstat,
                'notes': NOTES.get(name, ''), 'evidence_cmd': FV + ' -I -m py_compile ' + path + ' && ' + FV + ' -I /workspace/nox/channel/imptest.py'})
d2 = '/workspace/nox/bin/d2'
try: d2v = subprocess.run([d2, '--version'], capture_output=True, text=True, timeout=10).stdout.strip()
except Exception as e: d2v = 'ERR'
reg.append({'name': 'd2', 'version': d2v, 'path': d2, 'status': 'installed' if d2v.startswith('v') else 'HOLD', 'evidence_cmd': d2 + ' --version'})
ik = '/workspace/nox/bin/ik_llama-server'
reg.append({'name': 'ik_llama-server', 'version': 'built-seg5', 'path': ik, 'status': 'installed' if os.path.exists(ik) else 'HOLD', 'evidence_cmd': 'ls -la ' + ik})
man = {}
V = F + '/web/vendor_candidates'
cand = {'mermaid': (['dist/mermaid.min.js'], []), 'echarts': (['dist/echarts.min.js'], []), 'katex': (['dist/katex.min.js'], ['dist/katex.min.css']),
        'highlight.js': ([], []), 'marked': (['lib/marked.umd.js'], []), 'dompurify': (['dist/purify.min.js'], []),
        'cytoscape': (['dist/cytoscape.min.js'], []), 'svg-pan-zoom': (['dist/svg-pan-zoom.min.js'], []), 'markmap-lib': (['dist/browser/index.iife.js'], []),
        '@hpcc-js/wasm': (['dist/index.min.js'], []), '@ricky0123/vad-web': (['dist/bundle.min.js'], [])}
for name, (js, css) in cand.items():
    for d in sorted(set(glob.glob(V + '/' + name.replace('/', '_') + '@*') + glob.glob(V + '/' + name + '@*'))):
        base = d if os.path.isdir(d + '/dist') or os.path.isdir(d + '/lib') else (d + '/package' if os.path.isdir(d + '/package') else d)
        rel = os.path.relpath(base, V)
        jj = [j for j in js if os.path.exists(base + '/' + j)]; cc = [c for c in css if os.path.exists(base + '/' + c)]
        man[name] = {'dir': rel, 'js': jj, 'css': cc, 'version': d.split('@')[-1], 'ok': bool(jj)}
        reg.append({'name': 'web:' + name, 'version': man[name]['version'], 'path': base, 'status': 'candidate' if jj else 'HOLD:entry_not_found', 'evidence_cmd': 'ls ' + base + '/' + (js[0] if js else '')})
json.dump(man, open(V + '/MANIFEST.json', 'w'), indent=1)
json.dump({'generated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'entries': reg}, open(F + '/REGISTRY.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps([(e['name'], e['status']) for e in reg], ensure_ascii=False))
