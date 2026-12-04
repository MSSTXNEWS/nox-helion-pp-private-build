# slot35: добить подъём + форс-старт сервисов + статус в control_reports/up_status.txt. КОРОТКИЙ; тяжёлое — nohup. Обучение НЕ включается.
cd /workspace/nox || exit 0
mkdir -p ops control_reports state
cp -f control_repo/deploy/nox_bringup_all.py ops/nox_bringup_all.py
cp -f control_repo/deploy/nox_up_status.sh ops/nox_up_status.sh; chmod +x ops/nox_up_status.sh
echo "=== slot35: UP ALL $(date -u +%FT%TZ) ==="
# 1) мегаподъём: перезапуск только если не идёт и lock свободен (скрипт сам берёт flock state/bringup.lock)
if pgrep -f "[n]ox_bringup_all.py --apply" >/dev/null; then echo "мегаподъём жив pid=$(pgrep -f '[n]ox_bringup_all.py --apply' | head -1)"
else
  echo "# --- slot35 рестарт $(date -u +%FT%TZ) ---" >> control_reports/bringup.txt
  NOX_DEPLOY_DIR=/workspace/nox/control_repo/deploy nohup setsid python3 -I ops/nox_bringup_all.py --apply >> control_reports/bringup.txt 2>&1 < /dev/null &
  sleep 3; echo "мегаподъём перезапущен pid=$(pgrep -f '[n]ox_bringup_all.py --apply' | head -1)"
fi
# 2) supervisor: reread/update, ключевым autostart/autorestart=true, старт не-RUNNING (кроме GPU-обучения)
KEY='razum|brain|gateway|web8080|web_8080|body|llama|swap|nox_control_poll|selfwork|nox_bringup_watch'
SKIP='train|distill|finetune|lora|sft|dpo'
timeout 60 supervisorctl reread 2>&1 | tail -3; timeout 120 supervisorctl update 2>&1 | tail -5
for f in $(ls /etc/supervisor/conf.d/*.conf /etc/supervisord.d/*.conf /etc/supervisor/*.conf 2>/dev/null); do
  python3 -I - "$f" "$KEY" "$SKIP" <<'PY'
import re,sys
f,key,skip=sys.argv[1:4]
try: t=open(f).read()
except Exception: sys.exit()
parts=re.split(r'(?m)^(?=\[program:)',t); ch=0
for i,p in enumerate(parts):
    m=re.match(r'\[program:([^\]]+)\]',p)
    if not m or not re.search(key,m.group(1)) or re.search(skip,m.group(1)): continue
    for k in ("autostart","autorestart"):
        if re.search(r'(?m)^%s\s*=\s*true'%k,p): continue
        if re.search(r'(?m)^%s\s*='%k,p): p=re.sub(r'(?m)^%s\s*=.*$'%k,'%s=true'%k,p)
        else: p=p.rstrip('\n')+'\n%s=true\n'%k
        ch=1
    parts[i]=p
if ch: open(f,'w').write(''.join(parts)); print("autostart/autorestart обновлены:",f)
PY
done
timeout 60 supervisorctl reread 2>&1 | tail -2; timeout 120 supervisorctl update 2>&1 | tail -3
for n in $(supervisorctl status 2>/dev/null | grep -v RUNNING | awk '{print $1}' | grep -E "$KEY" | grep -vE "$SKIP"); do
  echo "start $n: $(timeout 40 supervisorctl start "$n" 2>&1 | tail -1)"; done
# 3) статус: фоном (пробы /chat могут быть долгими), слот ждёт до ~200с
rm -f control_reports/up_status.txt
nohup setsid bash ops/nox_up_status.sh >/dev/null 2>&1 < /dev/null &
for i in $(seq 1 40); do [ -s control_reports/up_status.txt ] && break; sleep 5; done
tail -n 60 control_reports/up_status.txt 2>/dev/null || echo "up_status.txt ещё собирается (читать позже)"
