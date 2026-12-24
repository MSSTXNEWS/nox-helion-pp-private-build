#!/bin/bash
# Две медленные ветки каскада. Копия файла -> правка -> проверка синтаксиса -> перезапуск только nox_micro_cortex_8126 -> замер. При сбое откат.
ROOT=${NOX_ROOT:-/workspace/nox}; cd "$ROOT" || exit 1
for s in STOP channel/STOP state/STOP /run/nox/STOP; do [ -e "$s" ] && { echo "СТОП: $s"; exit 1; }; done
F=services/nox_core/nox_v132_true_cascade_brain_synthesizer.py
B="$F.bak_$(date +%s)"; cp -p "$F" "$B" || exit 1
python3 - "$F" <<'PY' || { cp -p "$B" "$F"; echo "ПРАВКА НЕ ПРИМЕНЕНА"; exit 1; }
import re,sys,py_compile
p=sys.argv[1]; s=open(p,encoding='utf-8').read()
if "'enable_thinking': False" in s: print('уже исправлено'); sys.exit(0)
def sub(old,new):
    global s
    assert s.count(old)==1, f'не найдено ровно одно место: {old[:50]} ({s.count(old)})'
    s=s.replace(old,new)
m=re.findall(r"(?m)^([ \t]*)(body = \{'model': mdl, .*'temperature': 0\.35\})$",s)
assert len(m)==1,'не найден вызов ветки'
ind,line=m[0]
sub(ind+line, ind+line+"\n"+ind+"if port == 8190: body['chat_template_kwargs'] = {'enable_thinking': False}")
sub("msg.get('content') or msg.get('reasoning_content') or ''","msg.get('content') or ''")
sub("главный тезис за 3 строки.","главный тезис: две короткие строки.")
sub("bg_tacit}', 96, 12.0)","bg_tacit}', 48, 13.0)")
open(p,'w',encoding='utf-8').write(s); py_compile.compile(p,doraise=True); print('правка применена')
PY
up(){ for i in $(seq 1 20); do curl -sf -m 2 http://127.0.0.1:8126/health >/dev/null && return 0; sleep 1; done; return 1; }
supervisorctl restart nox_micro_cortex_8126
if ! up; then cp -p "$B" "$F"; supervisorctl restart nox_micro_cortex_8126; echo "ОТКАТ: 8126 не поднялся"; exit 1; fi
echo "копия: $B"
for n in 1 2; do
  echo "== каскад, прогон $n"
  curl -s -m 60 -H 'Content-Type: application/json' -d '{"query":"Сравни две стратегии масштабирования NOX на месяц и дай вердикт.","force_deep":true}' http://127.0.0.1:8126/v1/true_cascade | python3 -c '
import json,sys
try:
    d=json.load(sys.stdin); print(d.get("mode"), "веток", len(d.get("branches_used") or []), "из 4,", d.get("ms"), "мс")
    for k,v in (d.get("branches_diag") or {}).items(): print(" ",k,v.get("ok"),v.get("ms",""),v.get("err",""),"|",(v.get("text") or "")[:70].replace("\n"," "))
except Exception as e: print("нет ответа", type(e).__name__)'
done
echo "== КОНЕЦ"
