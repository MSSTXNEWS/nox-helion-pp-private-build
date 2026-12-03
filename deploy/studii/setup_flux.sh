#!/bin/bash
# Спутники flux: t5xxl (fp8 по умолчанию, NOX_T5=fp16 -> fp16), clip_l, ae(vae). Идемпотентно; нет сети/места -> HOLD (exit 0).
# Кладёт в $NOX_ROOT/models/clip и models/vae (studio.discover_flux их находит; setup_comfy.sh симлинкует в ComfyUI). Обучение не касается.
R=${NOX_ROOT:-/workspace/nox}; M=$R/models; HF=${HF_ENDPOINT:-https://huggingface.co}; MIR=${NOX_HF_MIRROR:-https://hf-mirror.com}
RESERVE=${NOX_FLUX_RESERVE_GB:-5}   # свободное, которое обязаны оставить после загрузки (ГБ)
hold(){ echo "HOLD: $1"; exit 0; }
[ -d "$R" ] || hold "нет $R (сервер NOX не развёрнут)"
find_one(){ find "$M" "$R/ComfyUI/models" -type f \( -iname "$1" \) ! -empty 2>/dev/null | head -1; }
T5N=t5xxl_fp8_e4m3fn.safetensors; T5GB=5; [ "${NOX_T5:-fp8}" = fp16 ] && { T5N=t5xxl_fp16.safetensors; T5GB=10; }
HAVE_T5=$(find_one 't5xxl*.safetensors'); HAVE_CL=$(find_one 'clip_l*.safetensors'); HAVE_AE=$(find_one 'ae.safetensors'); [ -n "$HAVE_AE" ] || HAVE_AE=$(find_one 'ae.sft'); [ -n "$HAVE_AE" ] || HAVE_AE=$(find_one '*flux*vae*.safetensors')
NEED=0; MISS=""
[ -n "$HAVE_T5" ] || { NEED=$((NEED+T5GB)); MISS="$MISS t5xxl"; }
[ -n "$HAVE_CL" ] || { NEED=$((NEED+1)); MISS="$MISS clip_l"; }
[ -n "$HAVE_AE" ] || { NEED=$((NEED+1)); MISS="$MISS ae"; }
echo "t5xxl=${HAVE_T5:-нет} clip_l=${HAVE_CL:-нет} ae=${HAVE_AE:-нет}"
[ -z "$MISS" ] && { echo "OK: все спутники flux на месте"; exit 0; }
mkdir -p "$M/clip" "$M/vae"
FREE=$(df -Pk "$M" | awk 'NR==2{print int($4/1048576)}')
[ "${FREE:-0}" -ge $((NEED+RESERVE)) ] || hold "мало места: свободно ${FREE}ГБ < нужно ${NEED}ГБ + запас ${RESERVE}ГБ (докачать:$MISS). Освободить (vacate) или NOX_T5=fp8"
command -v curl >/dev/null || hold "нет curl"
UP=""; for h in "$HF" "$MIR"; do curl -sI --max-time 8 "$h" >/dev/null 2>&1 && { UP=$h; break; }; done
[ -n "$UP" ] || hold "нет доступа к huggingface.co и зеркалу $MIR (сеть/прокси); докачать:$MISS"
ERR=0
dl(){ # $1=путь на HF, $2=файл; пробуем основной хост, потом зеркало
  [ -s "$2" ] && return 0
  for h in "$UP" "$HF" "$MIR"; do curl -fL --retry 3 --max-time 7200 -C - -o "$2.part" "$h/$1" && mv "$2.part" "$2" && { echo "скачано $2"; return 0; }; done
  echo "ОШИБКА: $1"; ERR=1; return 1; }
[ -n "$HAVE_T5" ] || dl comfyanonymous/flux_text_encoders/resolve/main/$T5N "$M/clip/$T5N"
[ -n "$HAVE_CL" ] || dl comfyanonymous/flux_text_encoders/resolve/main/clip_l.safetensors "$M/clip/clip_l.safetensors"
# ae: flux-dev VAE закрыт гейтом; идентичный ae.safetensors публикуется в FLUX.1-schnell (Apache-2.0, без токена)
[ -n "$HAVE_AE" ] || dl black-forest-labs/FLUX.1-schnell/resolve/main/ae.safetensors "$M/vae/ae.safetensors"
[ $ERR = 0 ] && echo "OK: спутники flux готовы" || echo "HOLD: часть спутников не скачана (см. ОШИБКА выше); повторный запуск докачает (-C -)"
exit 0
