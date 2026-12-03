#!/bin/bash
# NOX bring-up: ОДНА команда поднимает всё в правильном порядке. Идемпотентно (повтор безопасен), живое бэкапится, провал шага = честный HOLD, не обрыв.
# Порядок: brain_boot -> apply_speedups -> (rebuild_llamacpp если нет флагов KV-q8/MTP) -> vacate план+apply -> dl_daemon (нано первыми)
#          -> перезапуск swap (только если конфиг изменился или swap молчит; откат конфига при провале) -> проверка -> state/bringup_report.json
# Обучение НЕ включает (TRAIN_OK не создаёт).
# Env: NOX_ROOT(/workspace/nox) NOX_BRINGUP_DRY=1 (ничего живого: без vacate --apply/rebuild/dl/swap) NOX_BRINGUP_REBUILD=auto|0|1
#      NOX_BRINGUP_VACATE=1|0 NOX_BRINGUP_DL=1|0 NOX_BRINGUP_SWAP=auto|0|1 NOX_RAZUM_PORT(8790) NOX_SWAP_URL(http://127.0.0.1:8200)
export NOX_ROOT="${NOX_ROOT:-/workspace/nox}"; R="$NOX_ROOT"; D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ST="$R/state"; LOG="$ST/bringup.log"; STEPS="$ST/bringup_steps.jsonl"; TS=$(date +%s)
DRY="${NOX_BRINGUP_DRY:-0}"; REB="${NOX_BRINGUP_REBUILD:-auto}"; VAC="${NOX_BRINGUP_VACATE:-1}"; DL="${NOX_BRINGUP_DL:-1}"; SWM="${NOX_BRINGUP_SWAP:-auto}"
SWAP="${NOX_SWAP_URL:-http://127.0.0.1:8200}"; RP="${NOX_RAZUM_PORT:-8790}"; RZ="http://127.0.0.1:$RP"
SWY="${NOX_SW:-$R/serve/llama-swap.yaml}"; PY=python3; [ -x "$R/venv/bin/python" ] && PY="$R/venv/bin/python"
mkdir -p "$ST" 2>/dev/null; : > "$STEPS"
say(){ echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
step(){ # step <name> <ACTIVE|HOLD|SKIP|FAIL> <detail>
  say "[$1] $2 $3"; "$PY" -I -c 'import json,sys;print(json.dumps({"step":sys.argv[1],"state":sys.argv[2],"detail":sys.argv[3]},ensure_ascii=False))' "$1" "$2" "$3" >> "$STEPS"; }
say "=== nox_bringup start (root=$R dry=$DRY) ==="
shash(){ [ -f "$1" ] && sha256sum "$1" | cut -c1-16 || echo none; }
# 1. топология
if OUTP=$("$PY" "$D/razum/brain_boot.py" 2>&1); then step brain_boot ACTIVE "$(echo "$OUTP" | head -1 | cut -c1-200)"; else step brain_boot FAIL "$(echo "$OUTP" | tail -1 | cut -c1-200)"; fi
# 2. ускорения (сам бэкапит .bak и откатывает при ошибке)
SW0=$(shash "$SWY")
if [ "$DRY" = 1 ]; then step apply_speedups SKIP "dry"; elif [ -f "$D/apply_speedups.sh" ]; then
  mkdir -p "$ST/bringup_bak" && [ -f "$SWY" ] && cp -p "$SWY" "$ST/bringup_bak/llama-swap.yaml.$TS"
  if bash "$D/apply_speedups.sh" >/dev/null 2>&1; then step apply_speedups ACTIVE "$(grep -c HOLD "$ST/apply_speedups.log" 2>/dev/null) HOLD в логе"; else step apply_speedups FAIL "см. state/apply_speedups.log"; fi
else step apply_speedups HOLD "нет apply_speedups.sh"; fi
# 3. пересборка llama.cpp только если нет флагов
NEED=0; LB=$(grep -oE '[^ "]*llama-server' "$R/ops/advisor_serve.sh" 2>/dev/null | head -1); [ -x "$LB" ] || LB=$(command -v llama-server || echo "$R/bin/llama-server")
if [ -x "$LB" ]; then HLP=$("$LB" --help 2>&1); echo "$HLP" | grep -q -- "--cache-type-k" || NEED=1; echo "$HLP" | grep -q -- "draft-mtp" || NEED=1; else NEED=1; fi
if [ "$REB" = 1 ] || { [ "$REB" = auto ] && [ "$NEED" = 1 ]; }; then
  if [ "$DRY" = 1 ]; then step rebuild_llamacpp SKIP "dry (флаги нужны: $NEED)"; else
    bash "$D/rebuild_llamacpp.sh" >/dev/null 2>&1; L=$(grep -E "HOLD|OK|готово" "$ST/llamacpp_build.log" 2>/dev/null | tail -1 | cut -c1-160)
    step rebuild_llamacpp "$(echo "$L" | grep -q HOLD && echo HOLD || echo ACTIVE)" "$L"; bash "$D/apply_speedups.sh" >/dev/null 2>&1; fi
else step rebuild_llamacpp SKIP "флаги есть или NOX_BRINGUP_REBUILD=0"; fi
# 4. вытеснение fallback под апгрейды: план всегда, apply только при VAC=1 (vacate сам требует манифест+sha)
"$PY" -I "$D/vacate.py" > "$ST/bringup_vacate_plan.txt" 2>&1; step vacate_plan ACTIVE "$(tail -1 "$ST/bringup_vacate_plan.txt" | cut -c1-160)"
if [ "$DRY" != 1 ] && [ "$VAC" = 1 ]; then "$PY" -I "$D/vacate.py" --apply > "$ST/bringup_vacate_apply.txt" 2>&1; step vacate_apply ACTIVE "$(tail -1 "$ST/bringup_vacate_apply.txt" | cut -c1-160)"; else step vacate_apply SKIP "dry или NOX_BRINGUP_VACATE=0"; fi
# 5. докачка (нано-первыми — порядок внутри dl_daemon); уже идущую не перезапускаем
if [ "$DRY" = 1 ] || [ "$DL" != 1 ]; then step dl_daemon SKIP "dry или NOX_BRINGUP_DL=0"
elif pgrep -f dl_daemon.py >/dev/null; then step dl_daemon ACTIVE "уже идёт (pid $(pgrep -f dl_daemon.py | head -1))"
else mkdir -p "$R/agent/out"; ( cd "$R" && HF_HUB_ENABLE_HF_TRANSFER=1 nohup "$PY" "$D/dl_daemon.py" > "$R/agent/out/dl_daemon.log" 2>&1 & ); sleep 2
  pgrep -f dl_daemon.py >/dev/null && step dl_daemon ACTIVE "запущен, лог agent/out/dl_daemon.log" || step dl_daemon FAIL "не стартовал, см. agent/out/dl_daemon.log"; fi
# 6. swap: рестарт только при изменении конфига/молчании; провал -> откат конфига
swap_ok(){ curl -s -m 8 "$SWAP/v1/models" 2>/dev/null | grep -q '"data"'; }
if [ "$DRY" = 1 ] || [ "$SWM" = 0 ]; then step swap_restart SKIP "dry или NOX_BRINGUP_SWAP=0"
else SW1=$(shash "$SWY"); LAST=$(cat "$ST/bringup_swap.sha" 2>/dev/null)
  if [ "$SWM" = 1 ] || [ "$SW1" != "$LAST" ] || ! swap_ok; then
    supervisorctl restart nox_llama_swap >/dev/null 2>&1 || { pkill -f 'bin/llama-swap'; sleep 3; supervisorctl start nox_llama_swap >/dev/null 2>&1; }
    for i in 1 2 3 4 5 6; do sleep 3; swap_ok && break; done
    if swap_ok; then echo "$SW1" > "$ST/bringup_swap.sha"; step swap_restart ACTIVE "перезапущен, конфиг $SW1"
    else B=$(ls -t "$ST"/bringup_bak/llama-swap.yaml.* 2>/dev/null | head -1)
      if [ -n "$B" ] && [ -f "$SWY" ]; then cp -p "$B" "$SWY"; supervisorctl restart nox_llama_swap >/dev/null 2>&1; sleep 8
        step swap_restart HOLD "swap не поднялся с новым конфигом -> откат из $B; после отката: $(swap_ok && echo жив || echo молчит)"
      else step swap_restart HOLD "swap молчит, бэкапа нет"; fi; fi
  else step swap_restart SKIP "конфиг не менялся, swap жив"; fi
fi
# 7. топология после рестарта + проверка + единый отчёт
"$PY" "$D/razum/brain_boot.py" >/dev/null 2>&1
"$PY" -I - "$R" "$RZ" "$SWAP" "$STEPS" "$SW0" <<'PY'
import json, os, sys, time, shutil, urllib.request, subprocess
R, RZ, SWAP, STEPS = sys.argv[1:5]; ST = R + "/state"
def get(u, t=6):
    try:
        with urllib.request.urlopen(u, timeout=t) as r: return r.status, json.loads(r.read() or b"null")
    except Exception as e: return None, str(e)[:120]
def jl(p, d=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return d
checks = {}
for name, u in (("integration", RZ + "/integration"), ("health", RZ + "/health"), ("swap_v1_models", SWAP + "/v1/models")):
    c, b = get(u); checks[name] = {"url": u, "ok": c == 200, "code": c}
    if name == "swap_v1_models" and c == 200 and isinstance(b, dict): checks[name]["models"] = [m.get("id") for m in b.get("data", [])]
rep = jl(ST + "/integration_report.json", {}) or {}; topo = jl(ST + "/nox_topology.json", {}) or {}
active = {k: v.get("model") for k, v in (rep.get("roles_closed") or {}).items()}
waiting = [w["name"] for w in rep.get("waiting_for_download", [])]
ports = sorted({a.get("port") for a in topo.get("advisors", {}).values() if a.get("status") == "up" and a.get("port")} | set((topo.get("ports") or {}).keys() if isinstance(topo.get("ports"), dict) else [p.get("port", p) if isinstance(p, dict) else p for p in topo.get("ports") or []]), key=str)
try: free = round(shutil.disk_usage(R if os.path.isdir(R) else "/").free / 1e9, 1)
except Exception: free = None
dl = subprocess.run(["pgrep", "-f", "dl_daemon.py"], capture_output=True).returncode == 0
steps = [json.loads(l) for l in open(STEPS, encoding="utf-8") if l.strip()]
bad = [s["step"] for s in steps if s["state"] in ("FAIL", "HOLD")]
out = {"ts": time.time(), "when": time.strftime("%F %T"), "overall": "OK" if checks["integration"]["ok"] and checks["swap_v1_models"]["ok"] and not any(s["state"] == "FAIL" for s in steps) else "HOLD",
       "steps": steps, "holds_or_fails": bad, "checks": checks, "active_roles": active, "roles_missing": rep.get("roles_missing"),
       "waiting_for_download": waiting, "dl_daemon_running": dl, "free_gb": free, "live_ports": ports,
       "advisors_up": [k for k, v in topo.get("advisors", {}).items() if v.get("status") == "up"], "training": "OFF (не включалось)"}
tmp = ST + "/bringup_report.json.tmp"; json.dump(out, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); os.replace(tmp, ST + "/bringup_report.json")
print("bring-up:", out["overall"], "| ACTIVE ролей:", len(active), "| ждут докачки:", len(waiting), "| свободно ГБ:", free, "| порты:", ports, "| HOLD/FAIL:", bad or "нет")
PY
say "=== nox_bringup end -> $ST/bringup_report.json ==="
exit 0
