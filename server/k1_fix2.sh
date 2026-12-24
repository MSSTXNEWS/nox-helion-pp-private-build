#!/bin/bash
# Каскад до 5 с: модели общаются кодом, человеку развёрнутый ответ. Копия файла -> правка -> проверка синтаксиса -> перезапуск только nox_micro_cortex_8126 -> замер. При сбое откат.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
F=services/nox_core/nox_v132_true_cascade_brain_synthesizer.py
B="$F.bak_$(date +%s)"; cp -p "$F" "$B" || exit 1
python3 - "$F" <<'PY' || { cp -p "$B" "$F"; echo "ПРАВКА НЕ ПРИМЕНЕНА"; exit 1; }
import re,sys,py_compile
p=sys.argv[1]; s=open(p,encoding='utf-8').read()
if '# FAST5' in s: print('уже исправлено'); sys.exit(0)
def sub(old,new,must=True):
    global s
    if s.count(old)!=1:
        assert not must, f'не найдено ровно одно место: {old[:50]} ({s.count(old)})'
        return
    s=s.replace(old,new)
if "'enable_thinking': False" not in s:
    m=re.findall(r"(?m)^([ \t]*)(body = \{'model': mdl, .*'temperature': 0\.35\})$",s); assert len(m)==1,'не найден вызов ветки'
    ind,line=m[0]; sub(ind+line, ind+line+"\n"+ind+"if port == 8190: body['chat_template_kwargs'] = {'enable_thinking': False}")
sub("msg.get('content') or msg.get('reasoning_content') or ''","msg.get('content') or ''",False)
def branch(port,prompt,tok,to):
    global s
    s,n=re.subn(r"(ex\.submit\(_chat_call, %d, \([^)]*\), )'[^'\n]*'(, [^\n]*?, )\d+, [\d.]+\)"%port, lambda m: m[1]+repr(prompt)+m[2]+'%d, %.1f)'%(tok,to), s)
    assert n==1, f'ветка {port}: мест {n}'
branch(8122,'ROLE=CRITIC. Ответ только кодом NOX-CIP, по записи на строку: K=тезис; W=причина; N=число или NA; R=риск; A=действие>метрика. Без вступлений и связок, самое важное первым.',150,4.7)
branch(8127,'ROLE=ARCHITECT. Ответ только кодом NOX-CIP, по записи на строку: K=тезис; W=причина; N=число или NA; R=риск; A=действие>метрика. Без вступлений и связок, самое важное первым.',64,4.7)
branch(8190,'ROLE=STRATEGIST. Ответ только кодом NOX-CIP, по записи на строку: K=тезис; W=причина; N=число или NA; R=риск; A=действие>метрика. Без вступлений и связок, самое важное первым.',220,4.7)
s,n=re.subn(r"ex\.submit\(_chat_call, 8128, \('gemma', 'default'\), [^\n]*?, \d+, [\d.]+\)(?=[\"\n,]*\n[^\n]*f_ru)", "ex.submit(dict, ok=False, err='OFF_FAST_PATH')", s); assert n==1,f'ветка 8128: мест {n}'
s,n=re.subn(r"(\[f_cr, f_cd, f_gm, f_ru\], timeout=)[\d.]+",r"\g<1>4.8",s); assert n==1,'общий лимит'
sub("str(br['text'])[:320]","str(br['text'])[:1600]",False)
sub("synth_brief[:1400]","synth_brief[:6000]",False)
sub('СИНТЕЗИРУЙ воедино сильные идеи всех веток ниже','Ветки ниже переданы кодом NOX-CIP (K тезис, W причина, N число, R риск, A действие). РАЗВЕРНИ и СИНТЕЗИРУЙ их в ясный человеческий ответ',False)
s+='\n# FAST5\n'
open(p,'w',encoding='utf-8').write(s); py_compile.compile(p,doraise=True); print('правка применена')
PY
up(){ for i in $(seq 1 20); do curl -sf -m 2 http://127.0.0.1:8126/health >/dev/null && return 0; sleep 1; done; return 1; }
supervisorctl restart nox_micro_cortex_8126
if ! up; then cp -p "$B" "$F"; supervisorctl restart nox_micro_cortex_8126; echo "ОТКАТ: 8126 не поднялся"; exit 1; fi
echo "копия: $B"
echo "== где ещё ждут каскад (лимиты веб-сервера)"; grep -rn "true_cascade" services web 2>/dev/null --include=*.py | grep -v "def \|bak" | grep -i "timeout\|8126" | cut -c1-160 | head -6
echo "== каскад и итоговый ответ (до 4 минут)"
python3 - <<'PYA' > /tmp/nox_deep.txt
import json,time,urllib.request
def post(u,b,to): return json.load(urllib.request.urlopen(urllib.request.Request(u,json.dumps(b,ensure_ascii=False).encode(),{'Content-Type':'application/json'}),timeout=to))
q='Как NOX за месяц стать умнее и быстрее на этом сервере? Дай глубокий разбор и вердикт.'
try:
    t=time.time(); c=post('http://127.0.0.1:8126/v1/true_cascade',{'query':q,'force_deep':True},60)
    print('agent_id: OM-AI-001\nкаскад:',c.get('mode'),'веток',len(c.get('branches_used') or []),'из 4, за',round(time.time()-t,1),'с')
    for k,v in (c.get('branches_diag') or {}).items(): print(' ',k,v.get('ok'),v.get('ms'),v.get('err') or '')
    m=post_m=json.load(urllib.request.urlopen('http://127.0.0.1:8104/v1/models',timeout=5))['data'][0]['id']
    t=time.time(); first=None; out=[]
    b={'model':m,'messages':[{'role':'system','content':(c.get('living_context_ru') or '')+' Отвечай по-русски глубоко и развёрнуто: выводы, причины, цифры, риски, план по неделям. Не выдумывай замеры.'},{'role':'user','content':q}],'max_tokens':2000,'temperature':0.5,'stream':True,'chat_template_kwargs':{'enable_thinking':False}}
    with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8104/v1/chat/completions',json.dumps(b,ensure_ascii=False).encode(),{'Content-Type':'application/json'}),timeout=200) as r:
        for line in r:
            line=line.decode('utf-8','replace').strip()
            if not line.startswith('data:') or line.endswith('[DONE]'): continue
            d=(json.loads(line[5:]).get('choices') or [{}])[0].get('delta',{}).get('content')
            if d:
                if first is None: first=round(time.time()-t,1)
                out.append(d)
    print('первые слова ответа через',first,'с, весь ответ за',round(time.time()-t,1),'с\\nВОПРОС:',q,'\\n\\n'+(''.join(out) or 'ПУСТО'))
except Exception as e: print('ошибка',type(e).__name__,str(e)[:150])
PYA
cat /tmp/nox_deep.txt
CFG=secrets/drive_media_gdrive.conf
REM=$(rclone --config $CFG listremotes 2>/dev/null | head -1)
rclone --config $CFG --drive-root-folder-id 1qIc7A6T-dcU2Gvo_dGPQEkg6_3CQLRnH copyto /tmp/nox_deep.txt "${REM}TO_OM-AI-004 — OM-AI-001 — глубокий ответ $(date +%H%M).txt" 2>/dev/null && echo "отправлено на Диск" || echo "на Диск НЕ отправлено"
echo "== КОНЕЦ"
