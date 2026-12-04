# slot32: ЕДИНАЯ СТРАНИЦА reports.html в served-папке Резонанса (рядом со status.html/tasks.html): статус сервера + отчёты слотов + ответы/логи нокса + самотест каскада.
# Только чтение и запись одного HTML в уже обслуживаемую директорию. Без туннелей, без удалений, без ключей. Автообновление 30с (meta-refresh + фоновый цикл).
cd /workspace/nox || exit 0
WD=$(ls -d /workspace/nox/webserve 2>/dev/null | head -1)
[ -d "$WD" ] || WD=$(dirname "$(find /workspace/nox -maxdepth 3 -name index.html 2>/dev/null | grep -iE 'webserve|web-live|rezonans|serve' | head -1)" 2>/dev/null)
[ -d "$WD" ] || WD=/workspace/nox/pub
mkdir -p "$WD" ops
cat > ops/reports_page.py <<'PY'
import os, sys, glob, html, time, subprocess, json, re
R="/workspace/nox"; WD=sys.argv[1]
def sh(c, t=10):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=t).stdout
    except Exception as x: return "(ошибка: %s)"%x
def tail(p, n=40, w=3500):
    try:
        L=open(p, errors="replace").read().splitlines()[-n:]
        s="\n".join(L)
        return s[-w:]
    except Exception: return None
def sec(title, body):
    return '<h2>%s</h2><pre>%s</pre>'%(html.escape(title), html.escape(body if body.strip() else "(пусто)"))
def newest(pats, k=3):
    fs=[]
    for p in pats: fs+=glob.glob(p, recursive=True)
    fs=[f for f in set(fs) if os.path.isfile(f)]
    return sorted(fs, key=lambda f: os.path.getmtime(f), reverse=True)[:k]
def mt(f): return time.strftime("%m-%d %H:%M", time.gmtime(os.path.getmtime(f)))
out=[]
now=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
# 1. СТАТУС
st=[]
st.append("# uptime\n"+sh("uptime").strip())
st.append("# df /workspace\n"+sh("df -h /workspace | tail -2").strip())
st.append("# df /dev/shm\n"+sh("df -h /dev/shm | tail -2").strip())
st.append("# nvidia-smi\n"+(sh("nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu --format=csv,noheader").strip() or "(нет nvidia-smi)"))
sv=sh("supervisorctl status", 15)
bad=[l for l in sv.splitlines() if "RUNNING" not in l]
st.append("# supervisorctl: RUNNING=%d, не RUNNING=%d\n%s"%(sv.count("RUNNING"), len(bad), "\n".join(bad) or "(все RUNNING)"))
hj=sh("curl -s -m8 http://127.0.0.1:8790/health", 12)
try:
    h=json.loads(hj); roles=[]
    def walk(o, pre=""):
        if isinstance(o, dict):
            for k,v in o.items():
                if isinstance(v,(dict,list)): walk(v, pre+k+".")
                else: roles.append("%s%s = %s"%(pre,k,v))
        elif isinstance(o, list):
            for i,v in enumerate(o[:30]): walk(v, pre+"%d."%i)
    walk(h)
    key=[r for r in roles if re.search(r"active|hold|role|advis|model|loaded|ready|status|ok", r, re.I)]
    st.append("# /health (роли/ACTIVE)\n"+"\n".join((key or roles)[:60]))
except Exception:
    st.append("# /health\n"+(hj.strip()[:1500] or "(нет ответа от :8790)"))
out.append(sec("1. СТАТУС СЕРВЕРА СЕЙЧАС", "\n\n".join(st)))
# 2. ОТЧЁТЫ
CR=R+"/control_reports"
pri=["load_all_models","disk_cleanup","full_enable","megafix"]
body=[]
for n in pri:
    t=tail("%s/%s.txt"%(CR,n), 40)
    if t is None: t=tail("%s/logs/%s.txt"%(R,n), 40)
    body.append("===== %s.txt =====\n%s"%(n, t if t is not None else "(файла ещё нет)"))
slots=[f for f in glob.glob(CR+"/slot*.txt")]
slots.sort(key=lambda f: os.path.getmtime(f), reverse=True)
for f in slots[:8]:
    body.append("===== %s (%s UTC) =====\n%s"%(os.path.basename(f), mt(f), tail(f, 14, 1200) or ""))
out.append(sec("2. ОТЧЁТЫ ИСПОЛНЕНИЯ (control_reports)", "\n\n".join(body)))
# 3. ОТВЕТЫ НОКСА
nb=[]
for d in sorted(glob.glob(R+"/state/selfwork/out/*"), key=lambda p: os.path.getmtime(p), reverse=True)[:6]:
    nb.append("----- selfwork/out/%s (%s UTC) -----"%(os.path.basename(d), mt(d)))
    fs=newest([d+"/*.md", d+"/*.txt", d+"/*.json", d+"/**/*.md"], 2) if os.path.isdir(d) else [d]
    for f in fs:
        nb.append("[%s]\n%s"%(os.path.basename(f), tail(f, 25, 1500) or ""))
for p in [R+"/state/selfwork/selfwork.log", R+"/logs/selfwork.out"]:
    t=tail(p, 20, 1800)
    if t: nb.append("===== %s =====\n%s"%(p.replace(R+"/",""), t))
t=tail(R+"/logs/razum.log", 60, 6000)
nb.append("===== logs/razum.log (хвост: реплики каскада/чата) =====\n%s"%(t if t is not None else "(нет файла)"))
for f in newest([R+"/logs/*chat*", R+"/logs/*cascade*", R+"/agent/out/*"], 3):
    nb.append("===== %s (%s UTC) =====\n%s"%(f.replace(R+"/",""), mt(f), tail(f, 20, 1800) or ""))
out.append(sec("3. ОТВЕТЫ / ВЫВОД НОКСА (как есть, без правок)", "\n\n".join(nb)))
# 4. САМОТЕСТ КАСКАДА
cb=[]
for p in [R+"/state/night/probe_council.json", R+"/logs/fix_cascade_reliable.txt", R+"/logs/council_flags.txt", R+"/logs/fix_cascade.txt"]:
    t=tail(p, 30, 2500)
    cb.append("===== %s (%s) =====\n%s"%(p.replace(R+"/",""), mt(p) if t is not None else "-", t if t is not None else "(нет результата)"))
for f in newest([CR+"/*cascade*", CR+"/*council*", CR+"/*selftest*"], 3):
    cb.append("===== control_reports/%s (%s UTC) =====\n%s"%(os.path.basename(f), mt(f), tail(f, 25, 2000) or ""))
out.append(sec("4. САМОТЕСТ КАСКАДА (советники d>=2 / d>=3 non-null)", "\n\n".join(cb)))
page=('<!doctype html><html><head><meta charset=utf-8><meta http-equiv=refresh content=30><title>NOX REPORTS</title>'
 '<style>body{background:#0b0b10;color:#cfd3dc;font:13px/1.5 ui-monospace,monospace;padding:16px}h2{color:#8ab4f8;border-bottom:1px solid #333;padding-bottom:4px;margin-top:22px}'
 'pre{white-space:pre-wrap;word-break:break-word;font-size:12px;background:#12121a;padding:10px;border-radius:6px;max-height:60vh;overflow:auto}a{color:#c792ea}</style></head><body>'
 '<h1>NOX HELION — отчёты и статус</h1><div>сгенерировано %s UTC · автообновление 30с · <a href="/status.html">status</a> · <a href="/tasks.html">tasks</a></div>%s</body></html>')%(now, "".join(out))
tmp=WD+"/reports.html.tmp"
open(tmp,"w",encoding="utf-8").write(page); os.replace(tmp, WD+"/reports.html")
PY
cat > ops/reports_page.sh <<'SH'
#!/bin/bash
while true; do python3 /workspace/nox/ops/reports_page.py "__WD__" 2>/dev/null; sleep 30; done
SH
sed -i "s#__WD__#${WD//#/\\#}#g" ops/reports_page.sh
chmod +x ops/reports_page.sh
pkill -f reports_page.sh 2>/dev/null; sleep 1
python3 ops/reports_page.py "$WD" 2>&1 | tail -5
nohup bash ops/reports_page.sh >/dev/null 2>&1 &
sleep 2
# Базовый URL: ищем уже существующий публичный адрес в конфигах/состоянии (только чтение), иначе относительный путь.
BASE=""
for f in state/public_url state/web_url state/domain state/base_url ops/public_url; do [ -s "$f" ] && BASE=$(head -1 "$f" | tr -d ' \r\n') && break; done
[ -z "$BASE" ] && BASE=$(grep -rhoE 'https://[A-Za-z0-9.-]+\.(trycloudflare\.com|ngrok[a-z.-]*|loca\.lt|[a-z0-9-]+\.[a-z]{2,})' state/*url* logs/*tunnel* logs/*public* 2>/dev/null | grep -viE 'github|huggingface|hf-mirror|pypi' | tail -1)
echo "=== reports.html ==="
echo "Файл на сервере:  $WD/reports.html  ($(stat -c '%s байт, %y' "$WD/reports.html" 2>/dev/null))"
echo "Обслуживаемая директория: $WD (порт 8080, nox_web8080.py)"
if [ -n "$BASE" ]; then echo "URL: ${BASE%/}/reports.html"; else echo "URL (домен не найден в конфигах): /reports.html  <- открывать по адресу Резонанса владельца (там же, где /status.html и /tasks.html)"; fi
echo "Локальная проверка: $(curl -s -m5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/reports.html)  (200 = отдаётся веб-сервером)"
