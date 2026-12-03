echo "== slot4 САМОРАБОТА NOX: установка+старт =="; R=/workspace/nox; D=$(ls -d $R/repo/deploy/razum /workspace/*/deploy/razum 2>/dev/null | head -1); echo "src=$D"; [ -z "$D" ] && { git -C "$(pwd)" rev-parse --show-toplevel >/dev/null 2>&1 && D="$(git rev-parse --show-toplevel)/deploy/razum"; }
bash "$D/selfwork_install.sh"; sleep 2
echo "-- topology (код-модели) --"; NOX_ROOT=$R python3 $R/razum/brain_boot.py 2>&1 | tail -2; NOX_ROOT=$R python3 $R/razum/selfwork.py models | head -30
echo "-- сид очереди саморабота из канона v10 (добавляю, не затирая; дубли по id пропускаю) --"; SEED="$(dirname "$D")/canon_tasks/selfwork_seed.jsonl"; Q=$R/state/selfwork/queue.jsonl; mkdir -p "$R/state/selfwork"; touch "$Q"
if [ -f "$SEED" ]; then python3 - "$SEED" "$Q" <<'PYEOF'
import json,sys
seed,q=sys.argv[1:3]; have=set()
for l in open(q,encoding="utf-8",errors="replace"):
    try: have.add(json.loads(l).get("id"))
    except Exception: pass
n=0
with open(q,"a",encoding="utf-8") as o:
    for l in open(seed,encoding="utf-8"):
        try: t=json.loads(l)
        except Exception: continue
        if t.get("id") and t["id"] not in have: o.write(json.dumps(t,ensure_ascii=False)+"\n"); have.add(t["id"]); n+=1
print("seed: добавлено %d, всего id в очереди %d"%(n,len(have)))
PYEOF
else echo "HOLD: нет $SEED (git pull репозитория canon_tasks)"; fi
echo "-- первый прогон по zadachi_open (фон, лог state/selfwork/selfwork.log) --"; (NOX_ROOT=$R nohup python3 $R/razum/selfwork.py once > $R/logs/selfwork_once.out 2>&1 &); sleep 5
NOX_ROOT=$R python3 $R/razum/selfwork.py status; tail -n 8 $R/state/selfwork/selfwork.log 2>/dev/null
echo "-- очередь: open/done/ready_for_review (канон v10 засеян; обучение не включено) --"; NOX_ROOT=$R python3 $R/razum/selfwork.py status | head -c 1500; echo; wc -l < "$Q" 2>/dev/null
