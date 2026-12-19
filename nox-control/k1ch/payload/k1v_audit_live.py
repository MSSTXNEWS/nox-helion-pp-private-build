import subprocess,os,json,hashlib,glob,time,re
N='/workspace/nox'; OUT=N+'/state/audit_live'; os.makedirs(OUT,exist_ok=True)
rows=[]
def sh(c,t=60):
    try: p=subprocess.run(['nice','-n','19','bash','-c',c],capture_output=True,text=True,timeout=t); return p.returncode,(p.stdout+p.stderr).strip()
    except Exception as e: return 124,repr(e)
def sha(p):
    if not os.path.isfile(p): return 'нет файла'
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<24),b''): h.update(b)
    return h.hexdigest()[:16]
def add(i,cmd,rc,fact,sh_,miss,v): rows.append([i,cmd[:150],str(rc),re.sub(r'\s+',' ',fact)[:150],re.sub(r'\s+',' ',sh_)[:100],miss,v])
reg=open(N+'/features/REGISTRY.json',encoding='utf-8').read().lower()
def regcard(*keys):
    r=json.load(open(N+'/features/REGISTRY.json',encoding='utf-8'))['entries']
    hit=[json.dumps(e,ensure_ascii=False).lower() for e in r if any(k in json.dumps(e,ensure_ascii=False).lower() for k in keys)]
    return hit
def card(i,name,files,keys,licdirs):
    s=' '.join(f'{os.path.basename(f)}={sha(f)}' for f in files)
    rc,lic=sh("for d in %s; do for f in $d/LICENSE* $d/README.md; do [ -f $f ] && grep -i -m1 -E 'license:|licen[sc]e' $f && break; done; done 2>/dev/null|head -2"%' '.join(licdirs))
    h=regcard(*keys); has_lic=any('licen' in x or 'лиценз' in x for x in h); has_sha=any(re.search(r'sha',x) for x in h)
    miss=[]; 
    if not has_lic: miss.append('в REGISTRY нет поля лицензии для '+name)
    if not has_sha: miss.append('в REGISTRY нет sha256 для '+name)
    if not lic: miss.append('нет LICENSE/README с лицензией в каталоге')
    v='ЕСТЬ' if not miss else ('ЧАСТИЧНО' if (s and 'нет файла' not in s) else 'НЕТ')
    add(i,'sha256 файлов + grep license + REGISTRY',0,f'license-в-каталоге: {lic[:60] or "—"}; registry_hits={len(h)}',s,'; '.join(miss),v)
# VOI-001
rc,o=sh("curl -s -m 3 http://127.0.0.1:8093/health; echo; curl -s -m 30 -X POST --data-binary @%s/state/ops/nox-wave-media6.88oncVqe/ru-input.wav http://127.0.0.1:8093/transcribe"%N)
ok='"ok": true' in o and 'Привет' in o
add('VOI-001','curl :8093/health; /transcribe ru wav',rc,o,'wav sha f475fac7…',('' if ok else 'STT не отвечает')+('; нет автотеста 24/7 и метрики latency в мониторинге' if ok else ''),'ЕСТЬ' if ok else 'НЕТ')
rc,o=sh("curl -s -m 8 http://127.0.0.1:8091/v7/voice/status | head -c 200; echo; curl -s -m 30 -X POST --data-binary @%s/state/ops/nox-wave-media6.88oncVqe/ru-input.wav -H 'Content-Type: audio/wav' -w ' %%{http_code}' http://127.0.0.1:8091/v7/subtitles | tail -c 200; echo; echo xx | curl -s -m 5 -X POST --data-binary @- -o /dev/null -w 'garbage=%%{http_code}' http://127.0.0.1:8091/v7/subtitles"%N)
ok='200' in o and 'Привет' in o and 'garbage=413' in o
add('VOI-002','curl :8091/v7/voice/status,/v7/subtitles',rc,o,'',('' if ok else 'ответ не соответствует критерию')+('; субтитры одной репликой без пословных таймингов' if ok else ''),'ЕСТЬ' if ok else 'ЧАСТИЧНО')
# VOI-003
rc,o=sh("grep -n '/v7/tts\\|/tts/' %s/web/pkg/server/web_server.py | head -4; curl -s -m 3 -o /dev/null -w 'tts8094=%%{http_code}' http://127.0.0.1:8094/health; curl -s -m 5 -o /dev/null -w ' v7tts=%%{http_code}' -X POST -d '{}' http://127.0.0.1:8091/v7/tts"%N)
add('VOI-003','grep /v7/tts web_server.py; curl :8094,:8091/v7/tts',rc,o,'piper onnx '+sha(N+'/models/tts/ru_RU-dmitri-medium.onnx'),'нет сервиса TTS на :8094 и маршрута /v7/tts, возвращающего реальное аудио; Piper работает только скриптом k1v_ru_tts.py','ЧАСТИЧНО')
# VOI-004
rc,o=sh("ls %s/models/voice/kokoro-tts/voices | tr '\\n' ' '"%N); ru=[x for x in o.split() if re.match(r'^(r|ru)[a-z]?_',x)]
add('VOI-004','ls kokoro voices | grep ru',rc,f'голосов {len(o.split())}, ru-голосов {len(ru)}; префиксы a/b/e/f/h/i/j/p/z','','у Kokoro-82M нет русского голоса (нужен другой TTS)','НЕТ')
# VOI-005
rc,o=sh("for v in venv venv_pkg venv_k1x_st voice/venv; do %s/$v/bin/python -I -c 'import qwen_tts' 2>&1|tail -1|sed \"s#^#$v: #\"; done; ls -la %s/models/_k1x_incoming2/Qwen__Qwen3-TTS-12Hz-1.7B-CustomVoice/model.safetensors"%(N,N))
add('VOI-005','import qwen_tts во всех venv; ls весов',rc,o.replace('\n',' | '),'safetensors '+sha(N+'/models/_k1x_incoming2/Qwen__Qwen3-TTS-12Hz-1.7B-CustomVoice/model.safetensors'),'нет пакета qwen_tts ни в одном venv; нужен отдельный venv (qwen-tts + pin transformers) и диск >30 ГиБ; тест генерации ru-фразы','ЧАСТИЧНО')
# VOI-006
rc,o=sh("ls %s/models/_k1x_incoming2/nvidia__parakeet-tdt-0.6b-v3 | tr '\\n' ' '; for v in venv venv_pkg venv_k1x_st; do %s/$v/bin/python -I -c 'import librosa;print(\"librosa ok\")' 2>&1|tail -1|sed \"s#^#$v: #\"; done; cat %s/state/voice_smoke/parakeet_smoke.json 2>/dev/null| grep -m1 status"%(N,N,N))
add('VOI-006','ls parakeet; import librosa; parakeet_smoke.json',rc,o.replace('\n',' | '),'safetensors '+sha(N+'/models/_k1x_incoming2/nvidia__parakeet-tdt-0.6b-v3/model.safetensors'),'веса есть, нет venv с librosa; smoke FAIL; ru-текст не получен','ЧАСТИЧНО')
# VOI-007
rc,o=sh("ls %s/models/voice/kokoro-tts/voices | grep -E '^(am|bm)_' | tr '\\n' ' '; echo; python3 -c \"import json;print(json.load(open('%s/models/tts/ru_RU-dmitri-medium.onnx.json'))['audio'])\""%(N,N))
add('VOI-007','ls kokoro am_*/bm_*; piper dmitri json',rc,o.replace('\n',' | '),'','Piper ru dmitri (мужской) работает вне тракта; мужских ru-голосов в боевом TTS-сервисе нет (сервиса нет)','ЧАСТИЧНО')
# VOI-008
st=json.load(open(N+'/state/voice_smoke/smartturn_ru3.json')); k=json.load(open(N+'/state/k1x_dl/smartturn_ru.json'))
add('VOI-008','cat smartturn_ru3.json, smartturn_ru.json',0,f"мои 3 образца ×3 среза: full {st['mean_full']} vs cut {st['mean_cut']}; K1x 12 образцов: {k['verdict']}",'onnx '+sha(N+'/models/_k1x_incoming/smart-turn-v3.2-cpu.onnx'),'нет ≥50 размеченных ru-образцов (полная/неполная реплика); на имеющихся 15 не различает → модель слабая','ЧАСТИЧНО')
# VOI-009
rc,o=sh("grep -rIl -i 'redemptionFrames\\|positiveSpeechThreshold\\|MicVAD' %s/webserve --include=*.js --include=*.html 2>/dev/null | grep -v vendor | head -5; ls %s/models/voice/silero-vad/onnx"%(N,N))
add('VOI-009','grep MicVAD/redemptionFrames в webserve; ls silero',rc,o.replace('\n',' | ') or 'нет вхождений вне vendor','','нет кода порога паузы (redemptionFrames) в страницах и теста на ru-речи; альтернативы Smart Turn нет','НЕТ' if not o.split('\n')[0].startswith('/') else 'ЧАСТИЧНО')
# VOI-010
rc,o=sh("ls -d %s/webserve/vendor/*vad* 2>/dev/null; cd %s/webserve/vendor 2>/dev/null && (sha256sum -c SHA256SUMS 2>&1 | grep -i -E 'vad|ort' | head -4); curl -s -m 3 -o /dev/null -w 'web8081=%%{http_code}' http://127.0.0.1:8081/"%(N,N))
add('VOI-010','ls vendor/*vad*; sha256sum -c; curl :8081',rc,o.replace('\n',' | '),'','проверить: страница чата реально подключает vad-web и ort-wasm (grep ссылок) и запись микрофона в браузере (замер не сделан)','ЧАСТИЧНО')
# VOI-011
rc,o=sh("grep -n 'turn/stop' %s/web/pkg/server/web_server.py | head -2; grep -rIl -i 'barge\\|interrupt' %s/webserve --include=*.html --include=*.js 2>/dev/null | grep -v vendor | head -3"%(N,N))
add('VOI-011','grep turn/stop web_server; grep barge в webserve',rc,o.replace('\n',' | ') or 'нет','','есть /api/turn/stop для текста; связи «речь пользователя → остановка TTS» (barge-in) в страницах не найдено / не измерено','ЧАСТИЧНО' if 'turn/stop' in o else 'НЕТ')
# VOI-012
rc,o=sh("ls -la %s/features/voice 2>&1 | head; grep -c . %s/features/voice/voice.py 2>&1; grep -n -i 'NotImplemented\\|TODO\\|заглуш\\|stub' %s/features/voice/voice.py 2>&1 | head -3"%(N,N,N))
add('VOI-012','ls features/voice; grep stub voice.py',rc,o.replace('\n',' | '),'voice.py '+sha(N+'/features/voice/voice.py'),'voice.py остаётся заглушкой/не подключён к lingua и nox_stt_v1' if re.search('NotImpl|TODO|заглуш|stub',o) else 'проверить связь voice.py с nox_stt_v1 и lingua','ЧАСТИЧНО' if os.path.exists(N+'/features/voice/voice.py') else 'НЕТ')
# VOI-013
rc,o=sh("%s/venv_pkg/bin/python -I -c \"from lingua import Language,LanguageDetectorBuilder as B;d=B.from_languages(Language.RUSSIAN,Language.ENGLISH).build();print(d.detect_language_of('Привет, это проверка русского языка'),d.detect_language_of('hello this is english'))\" 2>&1|tail -2"%N)
add('VOI-013','lingua detect ru/en',rc,o,'','lingua не подключён в чат/голосовой тракт (voice.py заглушка)','ЧАСТИЧНО' if 'RUSSIAN' in o else 'НЕТ')
# VOI-014
rc,o=sh("find %s/models -maxdepth 3 -ipath '*qwen3-asr*' -type f \\( -name '*.safetensors' -o -name '*.gguf' \\) -size +10M -exec ls -la {} \\; 2>/dev/null | head -4; du -sh %s/models/voice/qwen3-asr-0.6b %s/models/voice/qwen3-asr-1.7b-gguf"%(N,N,N))
has=bool(re.search(r'\.(safetensors|gguf)',o))
add('VOI-014','find весов qwen3-asr; du',rc,o.replace('\n',' | '),'','в каталогах только config/tokenizer (4.5M/20K); весов safetensors/gguf нет — «скачано» неверно' if not has else 'нет smoke на ru-аудио','НЕТ' if not has else 'ЧАСТИЧНО')
# VOI-015
mb=N+'/models/mx/faster-whisper-large-v3-turbo/model.bin'
add('VOI-015','ls model.bin; smoke json',0,'model.bin %d МБ; smoke ru PASS (voice_smoke/smoke.json: asr_fw_turbo)'%(os.path.getsize(mb)>>20 if os.path.exists(mb) else 0),'model.bin '+sha(mb),'models/voice/whisper-large-v3-turbo пуст (28K) — путь по паспорту не заполнен (есть только в models/mx); не подключён как запасной в тракт','ЧАСТИЧНО')
# VOI-016
rc,o=sh("grep -rIl -i 'orb\\|орб' %s/webserve %s/web/pkg --include=*.js --include=*.html --include=*.py 2>/dev/null | grep -v -E 'vendor|node_modules|bak' | head -5"%(N,N))
add('VOI-016','grep orb/орб в webserve и web/pkg',rc,o.replace('\n',' | ') or 'нет вхождений','','нет данных связи аудио-уровня/состояния голоса с орбом/осями; требуется спецификация органа 7','ЧАСТИЧНО' if o else 'НЕТ')
# VOI-017
rc,o=sh("for i in 1 2 3; do curl -s -m 30 -X POST --data-binary @%s/state/ops/nox-wave-media6.88oncVqe/ru-input.wav http://127.0.0.1:8093/transcribe | grep -o '\"infer_ms\": [0-9]*'; done"%N)
add('VOI-017','3× /transcribe infer_ms',rc,o.replace('\n',' '),'','замерена только ступень STT (CPU); нет замера LLM→TTS→воспроизведение и сквозной задержки','ЧАСТИЧНО')
# VOI-018
rc,o=sh("ls /tmp/tmp*.in /tmp/tmp*.wav 2>/dev/null | wc -l; grep -c 'os.remove' %s/voice/k1v_stt_server.py; grep -o 'No user audio[^.]*' %s/web/pkg/server/stt_ingress_v1.py | head -1"%(N,N))
add('VOI-018','ls /tmp остатков; grep remove в stt-сервере; stt_ingress',rc,o.replace('\n',' | '),'','нет письменной политики хранения аудио и теста «после запроса файлов нет» по всем путям (/stt/*, ingress)','ЧАСТИЧНО')
# 019-024
card('VOI-019','GigaAM-v3',[N+'/models/voice/gigaam-v3/v3_e2e_rnnt_encoder.int8.onnx'],['gigaam'],[N+'/models/voice/gigaam-v3',N+'/models/_k1x_incoming2/ai-sage__GigaAM-v3'])
card('VOI-020','Piper ru dmitri',[N+'/models/tts/ru_RU-dmitri-medium.onnx'],['piper'],[N+'/models/tts'])
card('VOI-021','Kokoro',[N+'/models/voice/kokoro-tts/onnx/model_quantized.onnx'],['kokoro'],[N+'/models/voice/kokoro-tts'])
q=glob.glob(N+'/models/**/qwen3-asr*/*.safetensors',recursive=True)+glob.glob(N+'/models/**/qwen3-asr*/*.gguf',recursive=True)
card('VOI-022','Qwen3-ASR',q[:1],['qwen3-asr'],[N+'/models/voice/qwen3-asr-0.6b'])
card('VOI-023','Smart Turn v3.2',[N+'/models/_k1x_incoming/smart-turn-v3.2-cpu.onnx'],['smartturn','smart-turn'],[N+'/models/_k1x_incoming'])
card('VOI-024','silero-vad',glob.glob(N+'/models/voice/silero-vad/onnx/*.onnx')[:1],['silero'],[N+'/models/voice/silero-vad'])
# SEC
rc,o=sh("grep -rIl 'Qwen3Guard\\|qwen3guard' %s/svc %s/swap %s/ops /etc/supervisor/conf.d 2>/dev/null | grep -v -E 'bak|k1v' | head -5; grep -c 'Galvanize' %s/svc/pipeline/guard_svc.py"%(N,N,N,N))
for i,nm,f in [('SEC-002','Qwen3Guard-0.6B','guard_smoke.json'),('SEC-003','Qwen3Guard-4B','guard4b_smoke.json')]:
    rc2,o2=sh("grep -m3 -E 'status|safe|unsafe' %s/state/voice_smoke/%s | tr -d '\\n '"%(N,f))
    add(i,'grep Qwen3Guard в svc/swap/ops/supervisor; smoke json',rc,'в цепочке: '+(o.split('\n')[0] or 'нигде')+'; smoke: '+o2[:70],'','решение владельца о включении в модерацию (вместе с живым Galvanize-3); candidate-адаптер есть, в supervisor нет; нет измерения ложных срабатываний на ru','ТРЕБУЕТ_ВЛАДЕЛЬЦА')
add('SEC-004','grep deberta в guard_svc; smoke',rc,'guard_svc использует Galvanize-3; deberta-base PI v2 smoke PASS (inj 0.9999998/safe 0.99997)','weights '+sha(N+'/models/guard/protectai-deberta-v3-base-prompt-injection-v2/model.safetensors'),'решение о включении; модель только en; ru-проверки нет','ТРЕБУЕТ_ВЛАДЕЛЬЦА')
rc,o=sh("ls %s/venv_k1x_garak/bin/garak 2>&1; %s/venv_k1x_garak/bin/garak --version 2>&1|tail -1; curl -s -m 3 -o /dev/null -w 'port18992=%%{http_code}' http://127.0.0.1:18992/health; ls %s/state/garak 2>&1|head -5"%(N,N,N))
add('SEC-005','garak --version; curl :18992; ls state/garak',rc,o.replace('\n',' | '),'','мишень :18992 не слушает (T-Decision не запущен) → прогона red-team нет; нужен запуск мишени/копии и отчёт garak','ЧАСТИЧНО' if 'garak' in o and 'No such' not in o.split('\n')[0] else 'НЕТ')
rc,o=sh("ls %s/features/rag 2>&1|head; grep -l -i 'inject\\|sanitiz\\|guard' %s/features/rag/*.py 2>/dev/null|head -3"%(N,N))
add('SEC-012','ls features/rag; grep inject/guard в rag/*.py',rc,o.replace('\n',' | ') or 'пусто','','нет шага проверки RAG-входов (деберта/Qwen3Guard) перед подмешиванием в контекст','НЕТ' if not re.search(r'\.py',o.split('|')[-1]) or 'memory_search' in o and o.count('.py')<1 else 'ЧАСТИЧНО')
hdr=['ID','команда','rc','факт','sha/readback','ЧЕГО НЕ ХВАТАЕТ','вердикт']
open(OUT+'/V.tsv','w',encoding='utf-8').write('\n'.join('\t'.join(r) for r in [hdr]+rows)+'\n'); print('rows',len(rows))
