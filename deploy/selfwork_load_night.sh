#!/bin/bash
# Грузит ночной бэклог (canon_tasks/selfwork_night.jsonl) в очередь саморабота NOX: state/selfwork/queue.jsonl. СТЕЙДЖИНГ, живое не трогает.
# Идемпотентно: бэкап очереди -> ночные задачи ставятся В НАЧАЛО, дубли по id пропускаются, остальное сохраняется. Ничего не удаляет. Обучение не включает.
# Если служба nox_selfwork не запущена — ставит её штатным selfwork_install.sh (как slot4).
export NOX_ROOT="${NOX_ROOT:-/workspace/nox}"; R="$NOX_ROOT"; D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SEED="$D/canon_tasks/selfwork_night.jsonl"; Q="$R/state/selfwork/queue.jsonl"; mkdir -p "$R/state/selfwork" "$R/state/night" "$R/logs"; touch "$Q"
[ -f "$SEED" ] || { echo "HOLD: нет $SEED"; exit 0; }
cp -p "$Q" "$R/state/selfwork/queue.jsonl.bak.$(date +%s)"
python3 -I - "$SEED" "$Q" <<'PYE'
import json, sys, os
seed, q = sys.argv[1:3]; new, old, have = [], [], set()
for l in open(seed, encoding="utf-8"):
    try: t = json.loads(l)
    except Exception: continue
    if t.get("id"): new.append(t); have.add(t["id"])
for l in open(q, encoding="utf-8", errors="replace"):
    try: t = json.loads(l)
    except Exception: continue
    if t.get("id") not in have: old.append(t)
open(q + ".tmp", "w", encoding="utf-8").write("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in new + old)); os.replace(q + ".tmp", q)
print("ночных задач в начале очереди: %d, прежних сохранено: %d" % (len(new), len(old)))
PYE
if ! pgrep -f "razum/selfwork.py serve" >/dev/null; then echo "selfwork не запущен -> selfwork_install.sh"; bash "$D/razum/selfwork_install.sh" 2>&1 | tail -2; sleep 3; fi
NOX_ROOT="$R" python3 "$R/razum/selfwork.py" status 2>&1 | head -c 1200; echo
echo "selfwork читает очередь каждый цикл; результаты: $R/state/selfwork/out/<id>/ (applied=false). Проверки: bash $D/night/nox_night_probe.sh <council|illustrate|roles|features|web|perf|canon>"
