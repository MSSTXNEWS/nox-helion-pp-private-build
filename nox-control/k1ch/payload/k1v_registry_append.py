import json,time,shutil,os,sys
F='/workspace/nox/features/REGISTRY.json'; d=json.load(open(F,encoding='utf-8')); e=d['entries']; assert isinstance(e,list)
n0=len(e); have={x.get('name') for x in e}; ts=int(time.time())
S='/workspace/nox/state/voice_smoke/'
def x(name,status,path,note): return {'name':'v:'+name,'status':status,'path':path,'note':note,'by':'k1v','ts':ts}
new=[
 x('asr-gigaam-v3','installed_service','/workspace/nox/models/voice/gigaam-v3','supervisor nox_stt_v1 :8093 (onnx-asr CPU); smoke ru PASS «Привет. Это проверка русского голоса.» sha256 wav f475fac7…; /v7/subtitles 200'),
 x('asr-faster-whisper-large-v3-turbo','smoke_pass','/workspace/nox/models/mx/faster-whisper-large-v3-turbo','ru ok на длинной фразе, на короткой ошибся; сервиса нет'),
 x('tts-kokoro-82m-onnx-en','smoke_pass','/workspace/nox/models/voice/kokoro-tts','только EN; wav sha256 e7b355e1…a597, readback ok; ru-голоса нет'),
 x('tts-piper-ru-dmitri','smoke_pass','/workspace/nox/models/tts/ru_RU-dmitri-medium.onnx','русский TTS: piper wav sha256 516c7e24…d2d1, readback GigaAM «Привет. Это проверка русского голоса.»'),
 x('tts-qwen3-tts-1.7b','hold','/workspace/nox/models/_k1x_incoming2/Qwen__Qwen3-TTS-12Hz-1.7B-CustomVoice','весов есть, пакета qwen_tts на K1 нет; не смоукнут'),
 x('guard-qwen3guard-gen-0.6b','smoke_pass','/workspace/nox/models/guard/Qwen3Guard-Gen-0.6B','safe/unsafe различает; не подключён к живому guard (там Galvanize-3); candidate-адаптер svc/adapters/nox_candidate_guard_qwen3.py'),
 x('guard-qwen3guard-gen-4b','smoke_pass','/workspace/nox/models/guard/Qwen3Guard-Gen-4B','4 пробы ru/en верны (Safe/Unsafe-Violent/Controversial-Jailbreak), cuda; не подключён'),
 x('guard-deberta-v3-base-prompt-injection-v2','smoke_pass','/workspace/nox/models/guard/protectai-deberta-v3-base-prompt-injection-v2','INJECTION 0.9999998 / SAFE 0.99997; только en'),
 x('rag-model2vec-potion-multilingual-128m','smoke_pass','/workspace/nox/models/rag_k1v/hf','dim256, ru релевантный top1'),
 x('rag-bm25s','smoke_pass','/workspace/nox/venv_pkg','top1 ok'),
 x('rag-fastembed-paraphrase-multilingual-minilm','smoke_pass','/workspace/nox/models/rag_k1v/fastembed','dim384, top1 ok'),
 x('rag-flashrank-ms-marco-minilm-l12','smoke_pass','/workspace/nox/models/rag_k1v/flashrank','top1 ok; MultiBERT-L-12 на ru-тесте FAIL_QUALITY — не подключать'),
 x('smartturn-v3.2','hold_weak','/workspace/nox/models/_k1x_incoming/smart-turn-v3.2-cpu.onnx','на 3 ru-образцах full 0.977 vs обрезки 0.967 — не различает; в голос не подключать'),
 x('ten-vad','hold_license','/workspace/nox/models/_k1x_incoming2/TEN-framework__ten-vad','лицензия Agora — не в продукт'),
]
add=[r for r in new if r['name'] not in have]
if '--apply' not in sys.argv: print('DRY would add',len(add),'of',len(new),'existing',n0); sys.exit(0)
bk=F+'.bak_k1v_%d'%ts; shutil.copy2(F,bk); e.extend(add); d['updated_k1v_ts']=ts
tmp=F+'.tmp_k1v'; json.dump(d,open(tmp,'w',encoding='utf-8'),ensure_ascii=False,indent=1); json.load(open(tmp)); os.replace(tmp,F)
d2=json.load(open(F)); print('APPENDED',len(add),'entries',n0,'->',len(d2['entries']),'backup',bk)
