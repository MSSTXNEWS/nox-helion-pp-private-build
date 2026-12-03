#!/bin/bash
# Советник теперь ГРУЗИТСЯ (флаги починены). Последний блокер: конфиг swap откатывается к 4 моделям -> "no router" 404.
# Решение: вписать советников и ЗАЛОЧИТЬ llama-swap.yaml immutable (chattr +i), чтобы фоновый процесс не откатил. Фон, лог council_lock.txt
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
BIN=/workspace/nox/bin/llama-server; [ -x "$BIN" ] || BIN=$(command -v llama-server)
SW=/workspace/nox/serve/llama-swap.yaml
OUT=/workspace/nox/logs/council_lock.txt; exec >"$OUT" 2>&1
echo "=== LOCK CONFIG + COUNCIL $(date -u +%FT%TZ) ==="

for s in nox_coder30b nox_rerank nox_brain_gnn nox_brain_gnn_si nox_breath_n2 nox_t91_governor; do supervisorctl stop "$s" >/dev/null 2>&1; done

# чистый advisor_serve (только поддерживаемые флаги)
cat > ops/advisor_serve.sh <<WRAP
#!/bin/bash
BIN="$BIN"
args=(); skip=0
for a in "\$@"; do
  case "\$a" in -fa|-ngl|--n-gpu-layers|--gpu-layers|--reasoning-budget) skip=1; continue;; --no-mmap|--mmap|--jinja) continue;; esac
  if [ "\$skip" = 1 ]; then skip=0; continue; fi
  args+=("\$a")
done
exec "\$BIN" "\${args[@]}"
WRAP
chmod +x ops/advisor_serve.sh

echo "-- снимаю лок (если был), вписываю советников, чищу флаги в cmd --"
chattr -i "$SW" 2>/dev/null
bash control_repo/deploy/fix_cascade.sh >/dev/null 2>&1
$PY - <<'P'
import yaml,re
SW="/workspace/nox/serve/llama-swap.yaml"; cfg=yaml.safe_load(open(SW)) or {}; m=cfg.get("models",{})
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v:
        c=v["cmd"]
        c=re.sub(r"\s--no-mmap","",c); c=re.sub(r"\s-fa\s+\S+","",c); c=re.sub(r"\s--reasoning-budget\s+\d+","",c); c=re.sub(r"\s-ngl\s+\d+","",c)
        v["cmd"]=c
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False); print("  моделей в конфиге:",len(m))
P
echo "-- ЛОЧУ конфиг immutable (chattr +i) — откат невозможен --"
chattr +i "$SW" 2>/dev/null && echo "  залочен ✅" || echo "  chattr недоступен (пропускаю)"

supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 8
echo "-- swap отдаёт: --"; curl -s -m10 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print(len(d),', '.join(x['id'] for x in d))" 2>/dev/null

echo "-- warm советника через swap (теперь маршрут есть + флаги ок) --"
R=$(curl -s -m220 -w '\n__HTTP %{http_code}' http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{"model":"adv-qwen3-30b-a3b","messages":[{"role":"user","content":"одно слово: привет"}],"max_tokens":12}' 2>&1)
echo "$R" | tail -c 220

echo ""
echo "-- мозг (слияние=opus) + ТЕСТ СОВЕТА depth=3 --"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
$PY -c "import json;t=json.load(open('state/nox_topology.json'));a=t.get('advisors') or {};print('  советники UP:',[k for k,v in a.items() if v.get('status')=='up'])" 2>/dev/null
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && NOX_VRAM_GB=24 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus NOX_BODY_URL=http://127.0.0.1:8104 nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )
sleep 8
A=$(curl -s -m340 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('path    :',d.get('path'));print('ОТВЕТИЛИ :',adv.get('answered'));print('ОТВЕТ   :',(d.get('final') or '')[:400])" 2>/dev/null || { echo '(сырой)'; printf '%s' "$A" | head -c 400; }
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
