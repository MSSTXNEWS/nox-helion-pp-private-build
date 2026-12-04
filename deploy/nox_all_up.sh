#!/bin/bash
# nox_all_up.sh <inventory|list2|report> — «поднять ВСЁ». Идемпотентно, обучение OFF, ничего не удаляет. Отчёты -> control_reports/.
# inventory: что есть + что нокс сделал сам -> inventory_all.txt | list2: Лист 2 (модели через hf-mirror, RAM/диск по ram_budget) -> list2_load.txt | report: общий all_up.txt
R=/workspace/nox; CR=$R/control_reports; D=$R/control_repo/deploy; ST=$R/state
mkdir -p $CR $ST $R/logs; cd $R || exit 0
PY=$R/venv/bin/python; [ -x $PY ] || PY=python3
T() { timeout "${1:-20}" "${@:2}" 2>&1; }
case "$1" in
inventory)
O=$CR/inventory_all.txt; {
echo "=== INVENTORY ALL $(date -u +%FT%TZ) ==="
echo "--- диск/RAM"; df -h /workspace /dev/shm 2>&1; free -g 2>&1 | head -3
echo "--- ram_budget"; T 20 $PY -I $D/ram_budget.py --json
echo "--- модели в RAM (/dev/shm/nox)"; T 30 du -sh /dev/shm/nox /dev/shm/nox_cache; T 20 ls /dev/shm/nox | head -60
echo "--- модели на диске (верхний уровень)"; T 60 du -sh --max-depth=1 $R/models 2>/dev/null | sort -h | tail -40
echo "--- model_map.json (ключи/замаплено)"; T 20 $PY -I - <<'PY'
import json,os
for p in ("/workspace/nox/control_repo/deploy/model_map.json","/workspace/nox/state/model_map.live.json"):
    try:
        m=json.load(open(p)); print(p,type(m).__name__,len(m)); 
        it=m.items() if isinstance(m,dict) else enumerate(m)
        for k,v in list(it)[:80]: print("  ",k,str(v)[:140])
    except Exception as e: print(p,"-",e)
PY
echo "--- load_all_models_report"; T 10 head -c 3000 $ST/load_all_models_report.json
echo "--- supervisor"; T 30 supervisorctl status
echo "--- процессы (ключевые)"; pgrep -af 'razum|llama|nox_|selfwork|vllm' | cut -c1-160 | head -30
echo "--- порты"; (ss -ltn 2>/dev/null || netstat -ltn) | grep -E ':(8104|8790|8793|8080|8899)\b'
echo "--- razum /health"; T 12 curl -s -m 10 http://127.0.0.1:8790/health | head -c 1500; echo
echo "--- selfwork out (что нокс сделал сам)"; ls -lat $ST/selfwork/out 2>/dev/null | head -40; ls -lat $R/agent/out 2>/dev/null | head -15
echo "--- applied-флаги"; for f in $(ls -t $ST/selfwork/out/* $ST/selfwork/*.json 2>/dev/null | head -60); do grep -Ho '"applied"[[:space:]]*:[[:space:]]*[a-z]*' "$f" 2>/dev/null; done | sort | uniq -c | sort -rn | head -30
ls $ST/selfwork/*applied* $ST/*applied* 2>/dev/null
echo "--- razum-состояние"; ls -lat $ST/razum* $R/razum*/state* 2>/dev/null | head -20
echo "--- state (свежее)"; ls -lat $ST | head -30
echo "--- control_reports (свежее)"; ls -lat $CR | head -40
echo "--- обучение"; ls $ST/training* $R/state/*train* 2>/dev/null; grep -il 'train' /etc/supervisor/conf.d/*.conf 2>/dev/null
echo "--- memory_consent (НЕ создаём): $(ls $ST/memory_consent* 2>/dev/null || echo нет)"
} > $O.tmp 2>&1; mv -f $O.tmp $O; echo "inventory_all.txt готов ($(wc -l <$O) строк)";;
list2)
O=$CR/list2_load.txt
( {
echo "=== LIST2 LOAD $(date -u +%FT%TZ) (НЕ обучение; зеркало hf-mirror; бюджет ram_budget) ==="
export HF_ENDPOINT=https://hf-mirror.com HF_HUB_ENDPOINT=https://hf-mirror.com NOX_MIRROR=https://hf-mirror.com
echo "--- достижимость"; for h in hf-mirror.com huggingface.co modelscope.cn github.com; do printf "%s: " $h; timeout 10 curl -s -o /dev/null -m 8 -w "%{http_code}\n" https://$h || echo FAIL; done
echo "--- RAM до"; free -g | head -2; T 20 $PY -I $D/ram_budget.py --json
# освободить неактивное: кэш загрузок tmpfs (только файлы кэша), page cache; модели в /dev/shm/nox и тело :8104 не трогаем
[ -f $D/hf_cache_prune.py ] && T 120 $PY -I $D/hf_cache_prune.py /dev/shm/nox_cache | tail -3
sync; echo 1 > /proc/sys/vm/drop_caches 2>/dev/null && echo "page cache сброшен"
echo "--- RAM после"; free -g | head -2; BG=$(T 20 $PY -I $D/ram_budget.py); echo "budget_gb=${BG:-0}"
echo "--- план загрузки"; NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 T 120 bash $D/load_all_models.sh --plan | tail -60
if [ "${BG:-0}" -ge 1 ] 2>/dev/null; then echo "--- запуск загрузки (фон, RAM-бюджет ${BG}G; не влезло -> SKIP)"
else echo "--- бюджет 0: RAM не грузим; load_all_models сам пропустит RAM и положит на диск что влезает по NOX_DL_FLOOR_GB"; fi
if pgrep -f 'load_all_models\.(py|sh)' >/dev/null; then echo "загрузчик уже идёт pid=$(pgrep -f 'load_all_models\.py' | head -1)"
else NOX_ROOT=$R NOX_DEPLOY_DIR=$D NOX_LOAD_HEAVY=0 NOX_LOAD_GPU_TIER=0 nohup setsid bash $D/load_all_models.sh >> $R/logs/load_all_models.run.log 2>&1 < /dev/null &
  sleep 2; echo "загрузчик запущен pid=$(pgrep -f 'load_all_models\.py' | head -1)"; fi
echo "--- Лист 2: статус задач (из docs/NOX_EXEC_2_READY.md): $(grep -c '^### ' $R/control_repo/docs/NOX_EXEC_2_READY.md) карточек; интеграция движков — по карточкам SRV-FEAT/MODEL тонким адаптером через существующие deploy/*.sh (load_all_models, ingest_local_models, nox_full_enable); AI-код в web-live не пишем."
echo "--- прогресс загрузки"; tail -n 15 $R/logs/load_all_models.txt 2>/dev/null
} > $O.tmp 2>&1; mv -f $O.tmp $O ) ; echo "list2_load.txt готов";;
report)
O=$CR/all_up.txt; U=$CR/up_status.txt
{
echo "=== ALL UP $(date -u +%FT%TZ) ==="
if [ -s $U ]; then ALL=$(grep -m1 '^ВСЁ ПОДНЯТО' $U); else ALL="ВСЁ ПОДНЯТО: нет — up_status.txt ещё не собран"; fi
case "$ALL" in *": да"*) S=да;; *частично*) S=частично;; *": нет"*) S=нет;; *) S=частично;; esac
# частично, если ключевое поднято, но есть не-RUNNING
echo "ВСЁ ПОДНЯТО: $S"; echo "($ALL)"
echo "--- порты"; for p in 8104:тело 8790:каскад/мозг 8793:gateway 8080:веб; do q=${p%%:*}; (ss -ltn 2>/dev/null||netstat -ltn)|grep -qE "[:.]$q[[:space:]]" && echo "$q ${p#*:}: LISTEN" || echo "$q ${p#*:}: НЕТ"; done
echo "--- роли ACTIVE/HOLD"; T 12 curl -s -m 10 http://127.0.0.1:8790/health | grep -oE '"[a-zA-Z0-9_.-]+"[[:space:]]*:[[:space:]]*"?(ACTIVE|HOLD)[A-Z_]*"?' | head -60
echo "--- самотест совета (up_status)"; grep -E '^depth [23]' $U 2>/dev/null
echo "--- df"; df -h /workspace /dev/shm | cat
echo "--- модели in_ram"; T 20 du -sh /dev/shm/nox; ls /dev/shm/nox 2>/dev/null | head -40
echo "--- загрузка Лист 2"; tail -n 8 $CR/list2_load.txt 2>/dev/null
echo "--- что нокс сделал сам"; sed -n '/selfwork out/,/razum-состояние/p' $CR/inventory_all.txt 2>/dev/null | head -50
echo "--- supervisor RUNNING/не-RUNNING"; supervisorctl status 2>&1 | awk '{print $2}' | sort | uniq -c
echo "--- поллер"; tail -n 5 $CR/poller.log 2>/dev/null
} > $O.tmp 2>&1; mv -f $O.tmp $O; head -3 $O;;
*) echo "usage: $0 inventory|list2|report";;
esac
