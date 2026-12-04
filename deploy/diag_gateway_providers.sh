#!/bin/bash
# ДИАГ (read-only): какие советники шлюза :8793 РЕАЛЬНО отвечают сейчас. По каждому alias из ALIAS_PM роутера —
# крошечный запрос (model=provider/model), статус/ответил/латентность; группировка по провайдеру; llm7 = ЛОКАЛЬНЫЙ.
# Ничего не поднимает/не убивает. Лог: logs/gateway_providers.txt. Запуск: bash control_repo/deploy/diag_gateway_providers.sh
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
mkdir -p logs state; OUT=/workspace/nox/logs/gateway_providers.txt
exec > >(tee "$OUT") 2>&1
echo "=== ДИАГ ПРОВАЙДЕРОВ ШЛЮЗА $(date -u +%FT%TZ) ==="
echo -n "шлюз :8793 /health -> "; curl -s -m4 http://127.0.0.1:8793/health | head -c 100; echo
echo -n "роутер :4220 /health -> "; curl -s -m4 http://127.0.0.1:4220/health | head -c 100; echo
RT=/workspace/nox/router/advisors/advisor_router.py
echo "-- upstream llm7 из кода роутера --"
grep -nEi "llm7" "$RT" 2>/dev/null | grep -Ei "http|port|url|base" | head -8
PORTS=$(grep -Ei "llm7" "$RT" 2>/dev/null | grep -oE "(127\.0\.0\.1|localhost|0\.0\.0\.0):[0-9]{2,5}" | grep -oE "[0-9]+$" | sort -u | tr '\n' ' ')
echo "порты-кандидаты llm7: ${PORTS:-не найдены}"
for p in $PORTS; do echo -n "  :$p слушает? "; ss -lptn "sport = :$p" 2>/dev/null | tail -n +2 | head -2 | tr '\n' ' '; echo; done
echo "-- процессы llm7 --"; pgrep -af llm7 | grep -v "pgrep\|diag_gateway" | head -5 || true
echo
$PY - <<'PY'
import sys, json, time, urllib.request, urllib.error, concurrent.futures as cf
sys.path.insert(0, "/workspace/nox/router/advisors")
try:
    import advisor_router as R
    M = dict(getattr(R, "ALIAS_PM", {}) or {})
except Exception as e:
    print("ALIAS_PM недоступен:", e); sys.exit(0)
LOCAL = {"llm7"}
def probe(item):
    al, pm = item
    body = json.dumps({"model": pm, "messages": [{"role": "user", "content": "ответь одним словом: тест"}], "max_tokens": 8}).encode()
    t = time.time(); st = 0; ok = False
    try:
        r = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8793/v1/chat/completions", data=body,
                                   headers={"Content-Type": "application/json"}), timeout=45)
        st = r.status; m = json.load(r)["choices"][0]["message"]
        ok = bool((m.get("content") or m.get("reasoning_content") or "").strip())
    except urllib.error.HTTPError as e: st = e.code
    except Exception: st = 0
    return al, pm, st, ok, time.time() - t
res = []
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    res = list(ex.map(probe, M.items()))
by = {}
for al, pm, st, ok, dt in res: by.setdefault(pm.split("/")[0], []).append((al, pm, st, ok, dt))
for prov, rows in sorted(by.items()):
    loc = "ЛОКАЛЬНЫЙ" if prov in LOCAL else "внешний"
    print(f"== {prov} ({loc}): ответили {sum(r[3] for r in rows)}/{len(rows)} ==")
    for al, pm, st, ok, dt in rows:
        print(f"   {'OK ' if ok else '-- '} http={st:<3} {dt:5.1f}с  {al:28} {pm}")
good = [r for r in res if r[3] and r[1].split("/")[0] in LOCAL]
print("\nЛОКАЛЬНЫЕ (llm7), НАДЁЖНО ОТВЕЧАЮТ СЕЙЧАС:", ", ".join(f"{r[0]}[{r[1]}]" for r in good) or "НИКТО")
ext = [r for r in res if r[3] and r[1].split("/")[0] not in LOCAL]
print("Внешние, отвечающие сейчас:", ", ".join(r[0] for r in ext) or "никто (лимиты/cooldown)")
if not good: print("ВЫВОД: локальный llm7-бэкенд не отдаёт ответы -> реальный блокер на сервере (см. fix_cascade_reliable.sh).")
PY
echo "=== ГОТОВО -> logs/gateway_providers.txt ==="
