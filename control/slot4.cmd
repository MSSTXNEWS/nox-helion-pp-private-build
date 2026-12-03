echo "== slot4 САМОРАБОТА NOX: установка+старт =="; R=/workspace/nox; D=$(ls -d $R/repo/deploy/razum /workspace/*/deploy/razum 2>/dev/null | head -1); echo "src=$D"; [ -z "$D" ] && { git -C "$(pwd)" rev-parse --show-toplevel >/dev/null 2>&1 && D="$(git rev-parse --show-toplevel)/deploy/razum"; }
bash "$D/selfwork_install.sh"; sleep 2
echo "-- topology (код-модели) --"; NOX_ROOT=$R python3 $R/razum/brain_boot.py 2>&1 | tail -2; NOX_ROOT=$R python3 $R/razum/selfwork.py models | head -30
echo "-- сид очереди саморабота из канона v10 (добавляю, не затирая; дубли по id пропускаю) --"; SEED="$(dirname "$D")/canon_tasks/selfwork_seed.jsonl"; SEEDF="$(dirname "$D")/canon_tasks/selfwork_seed_full.jsonl"; Q=$R/state/selfwork/queue.jsonl; mkdir -p "$R/state/selfwork"; touch "$Q"
if [ -f "$SEED" ]; then python3 - "$SEED" "$SEEDF" "$Q" <<'PYEOF'
import json,sys,os
import re
seeds,q=sys.argv[1:3],sys.argv[3]; have=set()
for l in open(q,encoding="utf-8",errors="replace"):
    try: have.add(json.loads(l).get("id"))
    except Exception: pass
n=0
with open(q,"a",encoding="utf-8") as o:
    for seed in seeds:
      if not os.path.isfile(seed): continue
      for l in open(seed,encoding="utf-8"):
        try: t=json.loads(l)
        except Exception: continue
        if t.get("id") and t["id"] not in have: o.write(json.dumps(t,ensure_ascii=False)+"\n"); have.add(t["id"]); n+=1
print("seed: добавлено %d, всего id в очереди %d"%(n,len(have)))
# приоритет владельца: ум/самодописание первыми (стабильная сортировка, без потери строк)
MI=re.compile(r"рассужд|свод|на весах|независим\w+ источник|консилиум|волн|памят|калибр|рефлекс|арбитр|довод|совет|генерац\w+ (кода|тест)|самодопис|самопровер|ревью|self-?build|планиров|саморабот|самоулучш|selfcore|selfimprove",re.I)
rows=[]
for l in open(q,encoding="utf-8",errors="replace"):
    try: rows.append(json.loads(l))
    except Exception: pass
rows.sort(key=lambda t:t.get("prio",0 if MI.search(t.get("desc","")) else 1))
open(q+".tmp","w",encoding="utf-8").write("".join(json.dumps(t,ensure_ascii=False)+"\n" for t in rows)); os.replace(q+".tmp",q)
print("очередь пересортирована: ум/самодописание первыми, строк",len(rows))
PYEOF
else echo "HOLD: нет $SEED (git pull репозитория canon_tasks)"; fi
echo "-- concurrency = число живых код-моделей (максимум), служба nox_selfwork --"; NC=$(NOX_ROOT=$R python3 $R/razum/selfwork.py models 2>/dev/null | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))' 2>/dev/null); [ "${NC:-0}" -lt 1 ] && NC=1; echo "NOX_SELFWORK_CONCURRENCY=$NC"; export NOX_SELFWORK_CONCURRENCY=$NC
if command -v supervisorctl >/dev/null 2>&1 && [ -f /etc/supervisor/conf.d/nox_selfwork.conf ]; then sed -i '/^environment=/c\environment=NOX_ROOT="'$R'",NOX_SELFWORK_CONCURRENCY="'$NC'",NOX_SELFWORK_IDLE="20"' /etc/supervisor/conf.d/nox_selfwork.conf; supervisorctl reread >/dev/null; supervisorctl update >/dev/null; supervisorctl restart nox_selfwork 2>&1 | tail -1
else pkill -f "razum/selfwork.py serve" 2>/dev/null; sleep 1; (NOX_ROOT=$R NOX_SELFWORK_IDLE=20 nohup python3 $R/razum/selfwork.py serve > $R/logs/selfwork.out 2>&1 &); fi; sleep 5
NOX_ROOT=$R python3 $R/razum/selfwork.py status; tail -n 8 $R/state/selfwork/selfwork.log 2>/dev/null
echo "-- очередь: open/done/ready_for_review (канон v10 засеян; обучение не включено) --"; NOX_ROOT=$R python3 $R/razum/selfwork.py status | head -c 1500; echo; wc -l < "$Q" 2>/dev/null
