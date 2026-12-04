# slot47: ОПТИМИЗАЦИЯ GPU — применение KV-cache quant (q8_0) + cache-reuse через deploy/apply_speedups.sh.
# apply_speedups самодостаточен и БЕЗОПАСЕН: .bak живых файлов -> правка advisor_serve.sh (-ctk q8_0 -ctv q8_0, --cache-reuse 256)
#   + отдельная запись body-mtp в llama-swap.yaml -> bash -n/yaml-валидация -> откат из .bak при ошибке. Идемпотентно.
#   КАЖДЫЙ флаг под гардом: добавляется ТОЛЬКО если бинарь llama-server его принимает (llama-server --help); иначе SKIP с причиной
#   (напр. «нужна пересборка llama.cpp sm_75»). Квант V требует -fa on — проверяется. РЕСТАРТ swap НЕ делается (живое не роняем);
#   флаги вступают при следующем свап-загрузе модели совета. Тело :8104 и активный каскад не трогаются.
# Эффект-замер (нетто-выигрыш в 48 ГБ VRAM): baseline VRAM/RAM снимается ДО; дельта — на следующей загрузке совета (через мост по отчётам).
cd /workspace/nox || exit 0
mkdir -p control_reports state logs
S=control_repo/deploy/apply_speedups.sh
[ -f "$S" ] || { echo "HOLD: нет $S (git pull ops-activate в control_repo)"; exit 0; }
bash -n "$S" || { echo "HOLD: bash -n $S не прошёл"; exit 0; }
echo "=== BASELINE ДО (для замера нетто-эффекта KV-quant) ==="
echo "-- VRAM used,total МБ:"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 || echo "n/a"
echo "-- RAM:"; free -g 2>/dev/null | awk 'NR==1||NR==2'
echo "-- advisor_serve.sh до правки (строка llama-server):"; grep -nE 'llama-server' ops/advisor_serve.sh 2>/dev/null | grep -vE '^\s*#' | head -3 | cut -c1-240
echo "=== ЗАПУСК apply_speedups (идемпотентно, без рестарта) ==="
timeout 300 bash "$S" > control_reports/apply_speedups.run.log 2>&1
echo "-- лог применения:"; tail -40 state/apply_speedups.log 2>/dev/null | cut -c1-260
echo "=== ПОСЛЕ (конфиг; VRAM-дельта будет на следующей загрузке совета) ==="
echo "-- advisor_serve.sh после правки (строка llama-server):"; grep -nE 'llama-server|# nox-speedups' ops/advisor_serve.sh 2>/dev/null | grep -vE '^\s*#\s*$' | head -4 | cut -c1-240
echo "-- итог: KV-quant q8_0 экономит ~2x KV-cache -> длиннее контекст / больше советников в 48 ГБ при следующем свапе."
