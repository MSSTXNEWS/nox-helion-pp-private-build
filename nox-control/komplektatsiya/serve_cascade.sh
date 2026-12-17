#!/usr/bin/env bash
# Загрузка каскада в видеокарту и оперативку. Идемпотентно. BODY :8104 не трогает. Уважает STOP.
# S0 (T-pro) -> GPU если влезает с резервом 3 ГиБ, иначе CPU; A1/A2 -> CPU+RAM; SEARCH/EXTRA -> прогрев в page cache (серверы по требованию).
set -u
M=/workspace/nox/models/cascade17; BIN=/workspace/nox/bin/llama-server; CH=/workspace/nox/channel
LOG=$CH/serve_cascade.log; exec > >(tee -a $LOG) 2>&1
echo "== $(date -u +%T) serve_cascade"
[ -e /run/nox/STOP ] || [ -e /workspace/nox/STOP ] && { echo "STOP — выход"; exit 0; }
free_vram() { nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1; }
fsz() { stat -L -c %s "$1" 2>/dev/null | awk '{printf "%d",$1/1048576}'; }   # МиБ
up() { ss -ltn 2>/dev/null | grep -q ":$1 "; }
start() { # role port file ngl threads ctx np
  local role=$1 port=$2 f=$3 ngl=$4 th=$5 ctx=$6 np=$7
  [ -f "$f" ] || { echo "$role: нет файла $f"; return; }
  up $port && { echo "$role: уже слушает :$port"; return; }
  local cv=""; [ "$ngl" = "0" ] && cv="CUDA_VISIBLE_DEVICES="
  env $cv setsid nohup $BIN --host 127.0.0.1 --port $port --alias nox-$role -m "$f" -ngl $ngl -c $ctx --parallel $np \
     -fa on -ctk q8_0 -ctv q8_0 -t $th --jinja --load-mode mmap > $CH/serve_$role.log 2>&1 < /dev/null &
  echo "$role: запущен :$port ngl=$ngl t=$th c=$ctx pid=$!"
}
# A1, A2 на CPU/RAM
start a1 8111 "$(ls $M/A1/*.gguf | head -1)" 0 8 8192 1
start a2 8112 "$(ls $M/A2/*Q4_K_M.gguf | head -1)" 0 4 8192 1
# S0 T-pro
F=$(ls $M/S0_S1_S2/*.gguf 2>/dev/null | head -1); NEED=$(( $(fsz "$F") + 2800 + 3072 ))
if [ "$(free_vram)" -ge "$NEED" ]; then NGL=99; else NGL=0; echo "S0: VRAM мало (нужно $NEED МиБ) — CPU"; fi
start s0 8110 "$F" $NGL 8 8192 1
start tr 8115 "$(ls $M/TRANSLATOR/*.gguf 2>/dev/null | head -1)" 0 4 4096 1
# прогрев SEARCH/EXTRA в page cache (idle IO), серверы по требованию
for r in SEARCH EXTRA; do for f in $M/$r/*.gguf; do [ -f "$f" ] && (nohup nice -n 19 ionice -c3 cat "$f" > /dev/null 2>&1 &) && echo "$r: прогрев в RAM $f"; done; done
for i in $(seq 1 24); do sleep 5; ok=0; for p in 8110 8111 8112; do curl -fs -m 2 localhost:$p/health >/dev/null 2>&1 && ok=$((ok+1)); done; [ $ok -ge 3 ] && break; done
for p in 8110 8111 8112; do echo ":$p health=$(curl -s -m 2 localhost:$p/health)"; done
nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader; nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader; free -g | head -2
curl -fs -m 2 localhost:8104/health; echo " BODY"
