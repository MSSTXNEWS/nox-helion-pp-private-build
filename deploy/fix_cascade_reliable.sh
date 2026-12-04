#!/bin/bash
# НАДЁЖНЫЙ РАЗНОРОДНЫЙ СОВЕТ: совет d>=2 = ЛОКАЛЬНЫЕ llm7-советники РАЗНЫХ семейств, реально ответившие на пробе (через guard-защищённый шлюз :8793);
# внешние = только СТАРШИЕ d>=3. Своих процессов советников НЕ поднимаем (гварды убьют). Тело/флаги не трогаем. Лог: logs/fix_cascade_reliable.txt
cd /workspace/nox 2>/dev/null || exit 1
# ОБЩИЙ ЗАМОК РЕСТАРТА МОЗГА: slot11 (overnight S1), slot13/25 (full_enable s2), slot23 (самотест) и ручные запуски зовут этот скрипт -> никогда два рестарта :8790 одновременно.
# Второй вызывающий ждёт первого (до NOX_CASCADE_LOCK_WAIT_S=1700 с), затем идёт сам (флаги могли измениться — рестарт нужен), без гонки fuser -k / запуска razum_service.
mkdir -p state; exec 7>state/cascade_restart.lock
if command -v flock >/dev/null 2>&1; then
  if ! flock -n 7; then echo "другой рестарт каскада идёт (state/cascade_restart.lock) - жду до ${NOX_CASCADE_LOCK_WAIT_S:-1400}с"; flock -w "${NOX_CASCADE_LOCK_WAIT_S:-1400}" 7 || { echo "замок рестарта каскада занят >${NOX_CASCADE_LOCK_WAIT_S:-1400}с - выходим БЕЗ рестарта (HOLD)"; exit 0; }; fi
  echo "$$ $(date -u +%FT%TZ) ${NOX_CASCADE_CALLER:-?}" > state/cascade_restart.owner
fi
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
mkdir -p logs state; OUT=/workspace/nox/logs/fix_cascade_reliable.txt; exec > >(tee "$OUT") 2>&1
echo "=== НАДЁЖНЫЙ КАСКАД $(date -u +%FT%TZ) ==="
echo -n "шлюз :8793 -> "; curl -s -m4 http://127.0.0.1:8793/health | head -c 80; echo

echo "-- 1) карта + проба llm7 (холодный старт до 45с) + выбор разных семейств --"
$PY - <<'PY'
import sys, json, re, time, urllib.request, concurrent.futures as cf
sys.path.insert(0, "/workspace/nox/router/advisors")
ST = "/workspace/nox/state/"
try:
    import advisor_router as R; M = dict(getattr(R, "ALIAS_PM", {}) or {})
except Exception as e:
    print("ALIAS_PM недоступен:", e); M = {}
if M: json.dump(M, open(ST + "seniors_map.json", "w"), ensure_ascii=False, indent=1)   # senior_ask резолвит alias через эту карту
def fam(pm):
    s = pm.lower()
    for k, f in (("gemma", "gemma"), ("codestral", "mistral-code"), ("mistral", "mistral"), ("nemo", "mistral"), ("gpt-oss", "gpt-oss"),
                 ("llama", "llama"), ("qwen", "qwen"), ("phi", "phi"), ("deepseek", "deepseek")):
        if k in s: return f
    return s.split("/")[-1]
def probe(it):
    al, pm = it
    body = json.dumps({"model": pm, "messages": [{"role": "user", "content": "ответь одним словом: тест"}], "max_tokens": 8}).encode()
    t = time.time()
    try:
        m = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8793/v1/chat/completions", data=body,
            headers={"Content-Type": "application/json"}), timeout=45))["choices"][0]["message"]
        ok = bool((m.get("content") or m.get("reasoning_content") or "").strip())
    except Exception: ok = False
    return al, pm, ok, time.time() - t
loc = {a: pm for a, pm in M.items() if pm.startswith("llm7/")}
print("  llm7-алиасов в карте:", len(loc))
with cf.ThreadPoolExecutor(max_workers=4) as ex: rs = list(ex.map(probe, loc.items()))
for al, pm, ok, dt in rs: print(f"   {'OK ' if ok else '-- '} {dt:5.1f}с {al} -> {pm} [{fam(pm)}]")
pref = ["gemma", "mistral", "mistral-code", "gpt-oss", "llama", "qwen", "phi", "deepseek"]
pick, seen = [], set()
for al, pm, ok, dt in sorted((r for r in rs if r[2]), key=lambda r: (pref.index(fam(r[1])) if fam(r[1]) in pref else 99, r[3])):
    if fam(pm) in seen: continue                 # по одному на семейство = настоящее разнообразие
    seen.add(fam(pm)); pick.append(al)
pick = pick[:3]
ext = [a for a, pm in M.items() if not pm.startswith("llm7/")][:4]
d = {}
try: d = json.load(open(ST + "nox_env.json", encoding="utf-8")) or {}
except Exception: pass
d.update({"NOX_BODY_URL": "http://127.0.0.1:8104", "NOX_ADVISORS_GW": "http://127.0.0.1:8793/v1/chat/completions",
          "NOX_COUNCIL_LOCAL": ",".join(pick), "NOX_SENIORS": ",".join(ext),
          "NOX_COUNCIL_DEADLINE": "40", "NOX_SENIOR_DEADLINE": "12", "NOX_SVOD_MOA": "body", "NOX_SVOD_SELECT": "1",
          "NOX_VERIFY": "1", "NOX_DECOMP": "1", "NOX_REFINE": "1", "NOX_SATURATE_STOP": "1", "NOX_SELFCONSIST": "0"})
json.dump(d, open(ST + "nox_env.json", "w"), ensure_ascii=False, indent=1)
print("  СОВЕТ (локальный, разные семейства):", pick or "ПУСТО")
print("  СТАРШИЕ (внешние, d>=3):", ext or "нет")
print("  семейства:", sorted(seen))
open(ST + "council_pick.txt", "w").write(",".join(pick))
PY
PICK=$(cat state/council_pick.txt 2>/dev/null)

echo "-- 2) перезапуск мозга (по образцу activate_seniors.sh) --"
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 7>&- & )   # 7>&-: демон не держит замок рестарта   # env подхватится из state/nox_env.json
sleep 8

echo "-- 3) самотест depth=2 и depth=3 --"
for D in 2 3; do
  A=$(curl -s -m300 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d "{\"q\":\"в чём смысл жизни, кратко но глубоко\",\"source\":\"owner\",\"depth\":$D}")
  echo "  [depth=$D]"
  printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);a=d.get('advisors') or {};print('    path   :',d.get('path'));print('    совет  :',a.get('council'));print('    старшие:',a.get('seniors'));print('    ответили:',a.get('answered'));print('    verified:',d.get('verified'))" 2>/dev/null || { echo '    (сырой):'; printf '%s' "$A" | head -c 300; echo; }
done

echo
if [ -z "$PICK" ]; then
cat <<'TXT'
=== ДИАГНОЗ: НИ ОДИН ЛОКАЛЬНЫЙ llm7-СОВЕТНИК НЕ ОТВЕТИЛ ===
Совет оставлен ПУСТЫМ (честно: не тратим секунды на мёртвых). Каскад сейчас = тело + (внешние старшие на d3, если не в лимите).
Реальный блокер — СЕРВЕРНЫЙ: llm7-бэкенд за шлюзом :8793 не обслуживает запросы.
Следующий шаг: bash control_repo/deploy/diag_gateway_providers.sh -> смотрите блок «порты-кандидаты llm7» и «процессы llm7»:
  - если порт не слушает: запустить штатный сервис, который держит llm7 (тот, что под защитой гвардов; найти в supervisorctl status / процессах advisor_router),
    а не отдельный llama-server — отдельные процессы гварды убивают;
  - если слушает, но http != 200: смотреть лог этого сервиса (модели gemma-3-27b / mistral-Nemo / codestral не загружены или не помещаются в VRAM рядом с телом 22 ГБ).
После запуска повторить этот скрипт.
TXT
else
echo "=== ГОТОВО: совет = $PICK (проверено пробой). Логи: logs/fix_cascade_reliable.txt ==="
fi
