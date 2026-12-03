#!/bin/bash
# Карту держат ~24ГБ микроядер/студий, они РЕСПАВНЯТСЯ под supervisor (kill бесполезен). Для каждого GPU-процесса (кроме тела)
# находим его службу supervisor и делаем STOP (не вернётся). Освобождаем карту -> грузим совет. Службы вернём потом (на CPU).
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)

BODYPID=$(ss -lptnH 'sport = :8104' 2>/dev/null | grep -oE 'pid=[0-9]+' | head -1 | cut -d= -f2)
[ -z "$BODYPID" ] && BODYPID=$(fuser 8104/tcp 2>/dev/null | tr -d ' ')
SWAPPID=$(pgrep -f 'bin/llama-swap' | head -1)
echo "тело pid=$BODYPID (бережём), swap pid=$SWAPPID"

echo "== останавливаю службы, держащие карту (по SUPERVISOR_PROCESS_NAME из /proc) =="
STOPPED=""
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
  [ "$pid" = "$BODYPID" ] && continue
  [ "$pid" = "$SWAPPID" ] && continue
  prog=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep '^SUPERVISOR_PROCESS_NAME=' | cut -d= -f2)
  if [ -n "$prog" ]; then
    case ",$STOPPED," in *",$prog,"*) : ;; *) echo "  stop $prog (pid $pid)"; supervisorctl stop "$prog" >/dev/null 2>&1; STOPPED="$STOPPED,$prog";; esac
  else
    echo "  orphan kill pid=$pid"; kill "$pid" 2>/dev/null
  fi
done
sleep 5
# добить оставшиеся не-тело GPU процессы
for pid in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null); do
  [ "$pid" = "$BODYPID" ] && continue; [ "$pid" = "$SWAPPID" ] && continue
  kill -9 "$pid" 2>/dev/null
done
sleep 4
echo "VRAM после:"; nvidia-smi --query-gpu=memory.used,memory.free --format=csv,noheader 2>/dev/null
echo "остановлены службы:$STOPPED"
curl -s -m5 http://127.0.0.1:8104/health >/dev/null 2>&1 && echo "тело :8104 живо ✅" || echo "тело :8104 не отвечает ⚠"

echo "== advisor_serve: авто-подбор слоёв; заново вписать советников; рестарт swap =="
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  case "\$a" in -fa) skip=1; continue;; -ngl|--n-gpu-layers|--gpu-layers) skip=1; continue;; --no-mmap|--mmap) continue;; esac
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"; cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]; c=re.sub(r"\s--no-mmap","",c); c=re.sub(r"\s-fa\s+\S+","",c); c=re.sub(r"\s-ngl\s+\d+","",c); v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False); print("моделей в конфиге:",len(m))
P
supervisorctl restart nox_llama_swap 2>/dev/null; sleep 6

echo "== прямой запуск A3B советника (теперь место есть) =="
M=$(ls -S models/subcores/qwen3-30b-a3b-instruct/*.gguf 2>/dev/null | head -1)
timeout 90 "$BIN" -m "$M" --host 127.0.0.1 --port 8137 -c 4096 >/tmp/advf.log 2>&1 &
sleep 65
if curl -s -m8 http://127.0.0.1:8137/health >/dev/null 2>&1; then echo "ПРЯМОЙ ЗАПУСК: ✅ СОВЕТНИК ЗАГРУЗИЛСЯ"; grep -iE 'offloaded|CUDA0 buffer' /tmp/advf.log | tail -3; else echo "ПРЯМОЙ ЗАПУСК: ❌"; grep -iE 'out of memory|cudaMalloc|offloaded' /tmp/advf.log | tail -5; fi
fuser -k 8137/tcp 2>/dev/null; sleep 3

echo "== мозг + тест Совета =="
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m320 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:300])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 300; }
echo "VRAM_FINAL_DONE"
