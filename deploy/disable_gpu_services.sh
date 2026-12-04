#!/bin/bash
# НАВСЕГДА отключает службы, занимающие видеокарту (кроме тела/свопа/совета). VRAM освобождается ОСТАНОВКОЙ процесса,
# а не удалением весов (удаление файла чистит диск, не карту). Поэтому: stop + autostart=false -> служба не вернётся и не грузит карту.
# Также гасит лишние фоновые циклы (страж/сознание/мега), чтобы снять перегрузку. Веса на диске НЕ трогаем (reversible).
cd /workspace/nox 2>/dev/null || exit 1
OUT=/workspace/nox/logs/disable_gpu.txt; exec >"$OUT" 2>&1
echo "=== ОТКЛЮЧЕНИЕ GPU-СЛУЖБ $(date -u +%FT%TZ) ==="

# 0) снять лишнюю нагрузку: страж/сознание/мега-циклы
for p in ops/gpu_guard.pid ops/consciousness.pid ops/razum_watchdog.pid; do [ -f "$p" ] && kill "$(cat $p)" 2>/dev/null && echo "  стоп цикл: $p"; done
pkill -f 'mega_nox.sh' 2>/dev/null; pkill -f 'download_all.sh' 2>/dev/null

BODYPID=$(ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2); [ -z "$BODYPID" ] && BODYPID=$(fuser 8104/tcp 2>/dev/null | tr -d ' ')
SWAPPID=$(pgrep -f 'bin/llama-swap' | head -1)
CONFDIR=$(dirname "$(grep -rl 'program:nox_' /etc/supervisor* 2>/dev/null | head -1)")
echo "  тело=$BODYPID swap=$SWAPPID confdir=$CONFDIR"

echo "-- службы, держащие карту (кроме тела/свопа/совета) -> stop + autostart=false --"
DIS=""
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
  [ "$pid" = "$BODYPID" ] && continue; [ "$pid" = "$SWAPPID" ] && continue
  cmd=$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)
  echo "$cmd" | grep -qE 'big/council|subcores/qwen3-30b|warm/qwq|warm/qwen3|agents/qwen3coder|context/qwen25|advisor_serve|bin/llama-swap' && continue
  prog=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep '^SUPERVISOR_PROCESS_NAME=' | cut -d= -f2)
  if [ -n "$prog" ]; then
    case ",$DIS," in *",$prog,"*) : ;; *)
      supervisorctl stop "$prog" >/dev/null 2>&1
      # autostart=false в его .conf
      for c in "$CONFDIR"/*.conf; do grep -q "program:$prog\]" "$c" 2>/dev/null && { grep -q 'autostart' "$c" && sed -i 's/^autostart=.*/autostart=false/' "$c" || echo 'autostart=false' >> "$c"; }; done
      DIS="$DIS,$prog"; echo "  отключил: $prog (pid $pid)";;
    esac
  else
    kill -9 "$pid" 2>/dev/null; echo "  orphan kill: $pid"
  fi
done
supervisorctl reread >/dev/null 2>&1; supervisorctl update >/dev/null 2>&1
echo "ОТКЛЮЧЕНЫ:$DIS"
sleep 4
echo "-- VRAM после (должно остаться ~тело 22ГБ, свободно ~26ГБ) --"
nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null
curl -s -m5 http://127.0.0.1:8104/health >/dev/null 2>&1 && echo "тело :8104 живо ✅" || echo "тело :8104 ⚠"
echo "=== ГОТОВО === карта свободна под тело + swap(совет). Веса на диске целы (reversible)."
echo "Чтобы вернуть службу: supervisorctl status; правка autostart=true в её .conf; reread/update."
