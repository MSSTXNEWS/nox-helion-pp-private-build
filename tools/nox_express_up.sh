#!/bin/bash
# nox_express_up: обратный шаг к slot181 (stop). Поднимает ровно то, что было RUNNING до остановки (control_reports/stop_before.txt),
# пропуская: обучение (train|lora|sft|dpo|finetune|seed), уже работающее вне supervisor (порт слушает), keep-список. Деньги/ключи/обучение не трогает.
set -u; cd /workspace/nox || exit 1; umask 077
OUT=control_reports/express_up.txt; mkdir -p control_reports; exec > >(tee -a "$OUT") 2>&1
echo "=== EXPRESS UP $(date -u +%FT%TZ) ==="
SB=control_reports/stop_before.txt; [ -s "$SB" ] || { echo "нет $SB — беру текущий supervisorctl status (STOPPED/EXITED/FATAL)"; supervisorctl status > /tmp/sb.txt 2>&1; SB=/tmp/sb.txt; }
supervisorctl status > control_reports/up_before.txt 2>&1
SKIP_TRAIN='train|lora|sft|dpo|finetune|seed|enable_training'
python3 -I - "$SB" "$SKIP_TRAIN" > /tmp/express_plan.txt <<'PY'
import sys, re, glob, subprocess
sb, skip = sys.argv[1], re.compile(sys.argv[2], re.I)
was = [l.split()[0] for l in open(sb) if len(l.split()) > 1 and l.split()[1] in ("RUNNING", "STARTING", "BACKOFF")]
now = {l.split()[0]: l.split()[1] for l in subprocess.run(["supervisorctl", "status"], capture_output=True, text=True).stdout.splitlines() if len(l.split()) > 1}
conf = ""
for f in glob.glob("/etc/supervisor/**/*.conf", recursive=True) + glob.glob("/etc/supervisord.conf") + glob.glob("/workspace/nox/**/supervisor*.conf", recursive=True): 
    try: conf += "\n" + open(f).read()
    except Exception: pass
ss = subprocess.run("ss -ltn 2>/dev/null", shell=True, capture_output=True, text=True).stdout
listen = set(re.findall(r":(\d+)\s", ss))
def ports(name):
    m = re.search(r"\[program:%s\](.*?)(?=\n\[|\Z)" % re.escape(name), conf, re.S)
    return set(re.findall(r"--port[ =](\d{4,5})|-p (\d{4,5})\b|:(\d{4,5})\b", m.group(1))) if m else set()
wd = re.compile(r"guard|watch|manager|keeper|bringup|channels|megastart|selfwork|night")
for n in was:
    st = now.get(n)
    if st in ("RUNNING", "STARTING"): print("SKIP_RUNNING", n); continue
    if skip.search(n): print("SKIP_TRAIN", n); continue
    ps = {x for t in ports(n) for x in t if x}
    if ps & listen: print("SKIP_PORT_BUSY", n, ",".join(sorted(ps & listen))); continue
    print(("START_WD " if wd.search(n) else "START ") + n)
PY
grep -E '^SKIP' /tmp/express_plan.txt | head -60
ST=$(awk '$1=="START"{print $2}' /tmp/express_plan.txt); WD=$(awk '$1=="START_WD"{print $2}' /tmp/express_plan.txt)
echo "к запуску: $(echo $ST | wc -w) + сторожей $(echo $WD | wc -w)"
for grp in $(echo $ST | tr ' ' '\n' | paste -sd' ' | xargs -n 12 | tr ' ' ','); do timeout 240 supervisorctl start $(echo $grp | tr ',' ' ') 2>&1 | tail -n 12; done
# веб :8080 — адаптер /api/turn (если POST /api/turn ещё не 200)
code=$(curl -s -m 60 -o /tmp/turn.out -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"message":"Ответь одним словом: проверка","mode":"instant","cid":"express"}' http://127.0.0.1:8080/api/turn)
echo "POST :8080/api/turn до: $code"
if [ "$code" != "200" ] || ! grep -q '"t": *"delta"' /tmp/turn.out; then echo "перезапускаю веб через deploy/serve_web_8080.sh"; timeout 300 bash control_repo/deploy/serve_web_8080.sh 2>&1 | tail -8; sleep 5; fi
[ -n "$WD" ] && timeout 240 supervisorctl start $WD 2>&1 | tail -n 12
sleep 20
echo "== supervisorctl status"; supervisorctl status > control_reports/up_after.txt 2>&1
echo "RUNNING=$(grep -c RUNNING control_reports/up_after.txt) всего=$(wc -l < control_reports/up_after.txt)"; grep -v RUNNING control_reports/up_after.txt | cut -c1-100 | head -40
echo "== ДОКАЗАТЕЛЬСТВА"
for d in 2 3; do c=$(timeout 280 curl -s -m 270 -o /tmp/d$d.json -w '%{http_code}' -X POST http://127.0.0.1:8790/chat -H 'Content-Type: application/json' -d "{\"q\":\"Сравни кэш Redis и Memcached, коротко.\",\"source\":\"owner\",\"depth\":$d}"); echo "каскад d$d http=$c: $(python3 -c 'import json;print((json.load(open("/tmp/d'$d'.json")).get("final") or "NULL")[:200].replace("\n"," "))' 2>&1)"; done
c=$(curl -s -m 200 -o /tmp/turn2.out -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"message":"Сравни кэш Redis и Memcached, коротко.","mode":"think","cid":"express2"}' http://127.0.0.1:8080/api/turn)
echo "POST :8080/api/turn http=$c; первые строки:"; head -c 700 /tmp/turn2.out
echo; echo "== OPTIONS/CORS"; curl -s -m 10 -i -X OPTIONS -H 'Origin: null' -H 'Access-Control-Request-Method: POST' http://127.0.0.1:8080/api/turn | head -8
echo "== публичный URL (туннель)"; grep -rhoE 'https://[a-z0-9-]+\.(trycloudflare\.com|loca\.lt|ngrok[a-z.-]*|cloudflare[a-z.]*)' agent/out/*tunnel* agent/out/*chat_url* state/*url* state/*tunnel* 2>/dev/null | sort -u | head -5
echo "HTTP внешний: $(env | grep -E '^(PUBLIC_IPADDR|VAST_TCP_PORT_8080)=' | tr '\n' ' ')"
echo "EXPRESS_DONE $(date -u +%FT%TZ)"
