#!/bin/bash
# Диагноз: почему каскад=4, советников нет. Печатает файлы советников, конфиг swap, лог llama-swap. Ничего не удаляет.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
echo "==== 1) ФАЙЛЫ СОВЕТНИКОВ НА ДИСКЕ (есть .gguf?) ===="
for d in big/council/huihui-opus-35b big/council/glm-4.7-flash agents/qwen3coder30b subcores/qwen3-30b-a3b-instruct warm/qwq-32b warm/qwen3-32b context/qwen25-14b-1m; do
  f=$(ls -S models/$d/*.gguf 2>/dev/null | head -1)
  if [ -n "$f" ]; then printf "  ЕСТЬ  %-32s %s\n" "$d" "$(du -h "$f" 2>/dev/null | cut -f1) $(basename "$f")"
  else printf "  НЕТ   %-32s (нет .gguf; содержимое: %s)\n" "$d" "$(ls models/$d 2>/dev/null | head -3 | tr '\n' ',')"; fi
done
echo "==== 2) ЧТО СЕЙЧАС В КОНФИГЕ swap (adv-/ctx-) ===="
grep -nE '^\s{2}(adv-|ctx-|body|cascade|coder|opus|glm|qwq|qwen)' serve/llama-swap.yaml 2>/dev/null | head -30
echo "всего моделей в конфиге: $($PY -c "import yaml;print(len(yaml.safe_load(open('serve/llama-swap.yaml')).get('models',{})))" 2>/dev/null)"
echo "==== 3) swap СЕЙЧАС отдаёт (/v1/models) ===="
curl -s -m10 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),'шт:',', '.join(x['id'] for x in d))" 2>/dev/null || echo "swap молчит"
echo "==== 4) ЛОГ llama-swap (последние ошибки) ===="
tail -n 20 logs/llama-swap*.log 2>/dev/null || tail -n 20 /workspace/nox/logs/nox_llama_swap*.log 2>/dev/null || supervisorctl tail -2000 nox_llama_swap stderr 2>/dev/null | tail -20
echo "==== 5) ДИСК ===="
df -h /workspace | tail -1
echo "==== 6) ПЕРЕ-ВПИСАТЬ советников и перезапустить swap ===="
bash control_repo/deploy/fix_cascade.sh 2>&1 | tail -16
echo "==== 7) топология: советники up/down ===="
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('UP  :',[k for k,v in a.items() if v.get('status')=='up']);print('DOWN:',[k for k,v in a.items() if v.get('status')!='up'])" 2>/dev/null
echo "DIAG_DONE"
