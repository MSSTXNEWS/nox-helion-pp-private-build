#!/usr/bin/env bash
# Запускает ВЛАДЕЛЕЦ/ЛИДЕР в терминале K1. Поднимает число слотов писателя (:8111) и T-pro (:8110) до максимума,
# который влезает в видеопамять с резервом 3 ГиБ. Ступени 32 -> 16 -> 8 -> 4; не влезло -> следующая; всё мимо -> откат.
# Чат на это время может отвечать хуже или не отвечать: модели перезапускаются.
set -u
A=/etc/supervisor/conf.d/nox_role_analyze.conf; T=/workspace/nox/swap/nox_role_think.yaml
O=/workspace/nox/staging/selfwrite; D=/workspace/nox/staging/live_loop_par; CTX=${CTX_PER_SLOT:-4096}
B=$O/conf_backup_$(date -u +%Y%m%dT%H%M%SZ); mkdir -p "$B"; cp "$A" "$B/a.conf" || exit 1; cp "$T" "$B/t.yaml" || exit 1
free_mib() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1; }
ask() { curl -s -m 240 "127.0.0.1:$1/v1/chat/completions" -H 'Content-Type: application/json' -d "{\"model\":\"$2\",\"max_tokens\":8,\"messages\":[{\"role\":\"user\",\"content\":\"1+1\"}]}" | grep -q '"choices"'; }
reload() { supervisorctl reread >/dev/null; supervisorctl update nox_role_analyze >/dev/null; supervisorctl start nox_role_analyze >/dev/null 2>&1
           supervisorctl restart nox_role_think >/dev/null; }
healthy() { for i in $(seq 1 40); do ask 8111 nox-a1 && break; sleep 6; done; ask 8111 nox-a1 && ask 8110 tpro; }
touch "$O/parallel.stop"; echo "рой останавливается"; flock -w 1200 "$O/parallel.lock" true || echo "предупреждение: волна ещё идёт"
OK=0
TN=${TPRO_SLOTS:-4}  # T-pro плотная: каждый слот стоит ~1 ГиБ, писателю слоты дешевле
for N in 32 24 16 8 4; do
  cp "$B/a.conf" "$A"; cp "$B/t.yaml" "$T"
  sed -i -E "s/(--port 8111 .*) -c [0-9]+ --parallel [0-9]+/\1 -c $((N*CTX)) --parallel $N/" "$A"
  sed -i -E "s/ -c [0-9]+ --parallel [0-9]+/ -c $((TN*CTX)) --parallel $TN/" "$T"
  grep -q "^concurrencyLimit" "$T" || sed -i "/^  tpro:/a\\    concurrencyLimit: 1000" "$T"
  echo "пробую $N слотов"; reload
  if healthy && [ "$(free_mib)" -ge 3072 ]; then OK=$N; break; fi
  echo "  $N не влезло (свободно $(free_mib) МиБ)"
done
if [ "$OK" = 0 ]; then cp "$B/a.conf" "$A"; cp "$B/t.yaml" "$T"; reload; healthy && echo "ОТКАТ: всё как было" || echo "ВНИМАНИЕ: после отката модели не отвечают, копии в $B"; fi
rm -f "$O/parallel.stop"
printf '{"8110": %s, "8111": %s}\n' $((OK>0?TN:1)) $((OK>0?OK:1)) > "$O/gates.json"
cd "$D" && setsid nohup nice -n 19 python3 swarm_parallel.py --par 200 --max 100000 --budget 259200 > "$O/parallel_scaled.log" 2>&1 < /dev/null &
echo "слотов: $OK (0 = откат). Рой запущен заново, лог $O/parallel_scaled.log. Копии настроек: $B"
