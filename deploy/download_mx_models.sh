#!/usr/bin/env bash
# NOX HELION: загрузка 7 готовых MX-моделей (только инференс, БЕЗ обучения, БЕЗ удаления файлов).
# Запуск: bash deploy/download_mx_models.sh      Подмножество: MX_ONLY="01,02,04" bash deploy/download_mx_models.sh
# Env: MX_FLOOR_GB (по умолч. 20 свободных ГБ ПОСЛЕ загрузки), MX_PAR (параллелизм, по умолч. 3), MX_ROOT (/workspace/nox), HF_TOKEN (для gated).
# Порядок = приоритет: маленькие ценные сначала, большие (Chatterbox, FLUX) только если места хватает с сохранением порога.
set -u
ROOT="${MX_ROOT:-/workspace/nox}"; FLOOR_GB="${MX_FLOOR_GB:-20}"; PAR="${MX_PAR:-3}"; ONLY="${MX_ONLY:-}"
LOG="$ROOT/logs/download_mx.txt"; MAN="$ROOT/state/mx_models_manifest.json"
mkdir -p "$ROOT/logs" "$ROOT/state" "$ROOT/models/mx"
TMP="$(mktemp -d /tmp/mxdl.XXXXXX)"; mkdir -p "$TMP/res" "$TMP/rsv"
log(){ echo "[$(date '+%F %T')] $*" | tee -a "$LOG"; }

# ---- Репозитории HF. Пустой = не подтверждён -> ПРОПУСК с пометкой. -------------------------------
# id|repo|dir|ожид.ГБ|include-паттерн (пусто=всё)
REPO_01="fastino/gliner2.5-multi-v1"      # GLiNER2.5 multi (Fastino; оф. страница HF). Если владелец имел в виду другой (knowledgator/...) — поменяй здесь.
REPO_02="microsoft/llmlingua-2-bert-base-multilingual-cased-meetingbank"  # LLMLingua-2 multilingual (mBERT). ПОДТВЕРДИ что это нужный вариант (small/мультиязычный)
REPO_03="google/siglip2-base-patch16-224"
REPO_04="jingang/TabICL"                  # хостит чекпойнты пакета tabicl; качаем ТОЛЬКО tabicl-classifier-v2-20260212.ckpt (110МБ)
REPO_05="opencompass/CompassVerifier-3B"
REPO_06="black-forest-labs/FLUX.2-klein-4B"   # distilled 4B, Apache-2.0. Если gated -> НУЖЕН ТОКЕН HF
REPO_07="ResembleAI/chatterbox"           # Multilingual V3 в этом же репо (t3_model="v3" в коде); ПОДТВЕРДИ состав файлов после загрузки
INC_04="tabicl-classifier-v2-20260212.ckpt"
INC_01="" ; INC_02="" ; INC_03="" ; INC_05="" ; INC_06="" ; INC_07=""
# Порядок ввода владельца (петля ядра: GLiNER2.5 -> SigLIP2 -> LLMLingua-2 -> TabICLv2 -> выбор NOX -> FLUX/голос -> CompassVerifier -> исход в память):
#  1-й этап память: 01 GLiNER2.5 + 02 LLMLingua-2 (CPU) | 2-й зрение: 03 SigLIP2 | 3-й самооценка: 04 TabICLv2 (подключать ПОСЛЕ накопления исходов)
#  4-й творчество/ночь GPU: 06 FLUX.2 klein + 05 CompassVerifier | 5-й голос: 07 Chatterbox (только после слепого сравнения с Qwen-TTS).
# Дефолт: 01,02,03,04 грузятся всегда, если места хватает; 05,06,07 (большие) — только с запасом: порог + MX_OPT_MARGIN_GB (по умолч. 5).
ORDER="01 02 03 04 06 05 07"
OPT_MARGIN="${MX_OPT_MARGIN_GB:-5}"
declare -A NAME=([01]="GLiNER2.5 Multi" [02]="LLMLingua-2" [03]="SigLIP2 Base" [04]="TabICLv2 clf" [05]="CompassVerifier-3B" [06]="FLUX.2 klein 4B" [07]="Chatterbox MTL V3")
declare -A DIR=([01]=gliner25 [02]=llmlingua2 [03]=siglip2 [04]=tabicl2 [05]=compassverifier [06]=flux2klein [07]=chatterbox)
declare -A GB=([01]=1.2 [02]=0.8 [03]=1.6 [04]=0.12 [05]=7 [06]=17 [07]=3.4)   # запас сверху от заявленных

log "=== NOX MX download start; floor=${FLOOR_GB}GB par=${PAR} only='${ONLY:-all}' ==="
log "df -h /workspace:"; df -h /workspace 2>&1 | tee -a "$LOG"

# ---- huggingface CLI ----
HFC=""
pick(){ if command -v hf >/dev/null 2>&1; then HFC="hf"; elif command -v huggingface-cli >/dev/null 2>&1; then HFC="huggingface-cli"; else HFC=""; fi; }
pick
if [ -z "$HFC" ]; then log "huggingface_hub не найден -> pip install"; pip install -q -U --break-system-packages huggingface_hub >>"$LOG" 2>&1 || pip install -q -U huggingface_hub >>"$LOG" 2>&1; hash -r; pick; fi
[ -z "$HFC" ] && { log "ОШИБКА: нет ни hf, ни huggingface-cli"; exit 1; }
log "CLI: $HFC"

avail_gb(){ df -Pk "$ROOT" | awk 'NR==2{printf "%.2f", $4/1024/1024}'; }
reserved_gb(){ cat "$TMP"/rsv/* 2>/dev/null | awk '{s+=$1}END{printf "%.2f", s+0}'; }

manifest_add(){  # id repo dir  -> sha256 весов + размер в манифест (под flock)
  python3 - "$MAN" "$1" "$2" "$3" <<'PY'
import sys,os,json,hashlib,fcntl,time
man,id_,repo,d=sys.argv[1:5]
W=(".safetensors",".bin",".ckpt",".pt",".pth",".onnx",".gguf")
files=[]
for r,ds,fs in os.walk(d):
    ds[:]=[x for x in ds if x!=".cache"]
    for f in fs:
        if f.endswith(W):
            p=os.path.join(r,f); h=hashlib.sha256()
            with open(p,"rb") as fh:
                for b in iter(lambda:fh.read(1<<24),b""): h.update(b)
            files.append({"file":os.path.relpath(p,d),"sha256":h.hexdigest(),"bytes":os.path.getsize(p)})
tot=sum(os.path.getsize(os.path.join(r,f)) for r,ds,fs in os.walk(d) for f in fs)
ent={"id":id_,"repo":repo,"path":d,"total_bytes":tot,"weights":files,"ts":time.strftime("%F %T")}
with open(man+".lock","w") as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    try: m=json.load(open(man))
    except Exception: m={}
    m[id_]=ent
    tmp=man+".tmp"; json.dump(m,open(tmp,"w"),ensure_ascii=False,indent=1); os.replace(tmp,man)
print(len(files),"weight files, total",tot)
PY
}

worker(){
  local id="$1" repo dir inc d
  eval "repo=\$REPO_$id; inc=\$INC_$id"; d="$ROOT/models/mx/${DIR[$id]}"; local tag="NX10-MX-$id"
  setres(){ echo "$1|$2" > "$TMP/res/$id"; }
  if [ -z "$repo" ]; then log "ПРОПУЩЕНО (repo не задан, ПОДТВЕРДИ): $tag"; setres SKIP "-"; return; fi
  # уже есть? (не пусто и без .incomplete)
  if [ -d "$d" ] && [ -n "$(ls -A "$d" 2>/dev/null)" ] && ! find "$d" -name '*.incomplete' 2>/dev/null | grep -q .; then
    log "УЖЕ ЕСТЬ: $tag ($d)"; grep -q "\"$id\"" "$MAN" 2>/dev/null || manifest_add "$tag" "$repo" "$d" >>"$LOG" 2>&1
    setres EXISTS "$(du -sh "$d" | cut -f1)"; return; fi
  # проверка места + резерв под flock (корректно при параллели)
  local need="${GB[$id]}" ok fl="$FLOOR_GB"
  case "$id" in 05|06|07) fl=$(awk -v f="$FLOOR_GB" -v m="$OPT_MARGIN" 'BEGIN{print f+m}');; esac
  ok=$( ( flock 9; av=$(avail_gb); rs=$(reserved_gb)
          if awk -v a="$av" -v r="$rs" -v n="$need" -v f="$fl" 'BEGIN{exit !(a-r-n>=f)}'; then echo "$need" > "$TMP/rsv/$id"; echo yes; else echo "no $av $rs"; fi ) 9>"$TMP/lock" )
  if [ "${ok%% *}" != "yes" ]; then log "ПРОПУЩЕНО (мало места): $tag (нужно ~${need}ГБ, порог ${FLOOR_GB}ГБ; avail/resv: ${ok#no })"; setres SKIP "-"; return; fi
  log "СТАРТ: $tag ${NAME[$id]} <- $repo (~${need}ГБ)"; mkdir -p "$d"
  local out="$TMP/out_$id" rc args=("$repo" --local-dir "$d")
  [ -n "$inc" ] && args+=(--include "$inc")
  HF_HUB_ENABLE_HF_TRANSFER=0 $HFC download "${args[@]}" >"$out" 2>&1; rc=$?
  tail -c 3000 "$out" >>"$LOG"
  rm -f "$TMP/rsv/$id"
  if [ $rc -ne 0 ]; then
    if grep -qiE '401|403|gated|restricted|access to model|must be authenticated|log in' "$out"; then
      log "НУЖЕН ТОКЕН HF: $tag ($repo) -> export HF_TOKEN=... и прими лицензию на странице модели"; setres NEEDS_TOKEN "-"
    else log "ОШИБКА загрузки rc=$rc: $tag (повтори запуск — докачает)"; setres FAIL "-"; fi
    return; fi
  log "OK скачано: $tag; считаю sha256..."; manifest_add "$tag" "$repo" "$d" >>"$LOG" 2>&1
  setres OK "$(du -sh "$d" | cut -f1)"
}

sel(){ [ -z "$ONLY" ] && return 0; case ",$ONLY," in *",$1,"*|*",NX10-MX-$1,"*) return 0;; esac; return 1; }

for id in $ORDER; do
  sel "$id" || { echo "SKIP|-" > "$TMP/res/$id"; continue; }
  # окно параллелизма (порядок приоритета сохраняется: большие стартуют последними)
  while [ "$(jobs -rp | wc -l)" -ge "$PAR" ]; do wait -n 2>/dev/null || sleep 2; done
  worker "$id" &
  sleep 1
done
wait

log "=== ИТОГ ==="
{ printf "%-12s %-12s %-8s %s\n" ID STATUS SIZE PATH
  for id in 01 02 03 04 05 06 07; do r="$(cat "$TMP/res/$id" 2>/dev/null || echo "-|-")"
    sel "$id" || r="NOT_SELECTED|-"
    printf "%-12s %-12s %-8s %s\n" "NX10-MX-$id" "${r%%|*}" "${r#*|}" "$ROOT/models/mx/${DIR[$id]}"; done; } | tee -a "$LOG"
log "df после:"; df -h /workspace 2>&1 | tee -a "$LOG"; log "Манифест: $MAN"

cat <<'NOTE' | tee -a "$LOG"

NOTE (следующий шаг, НЕ запускается автоматически): CompassVerifier-3B как критик каскада.
  1) Запусти сервис (GPU при наличии памяти, иначе CPU медленно):  python3 deploy/mx_compassverifier_critic.py --port 8765 &
  2) Включи в мозге:  export NOX_CRITIC_URL=http://127.0.0.1:8765/score  (smart_chat._verify() читает его; без переменной поведение прежнее)
  3) Откат: unset NOX_CRITIC_URL (или NOX_VERIFY=0) и остановить процесс.
FLUX/Chatterbox/SigLIP/GLiNER/LLMLingua/TabICL только скачаны + manifest; в живые пути НЕ подключены.
NOTE
rm -rf "$TMP"
