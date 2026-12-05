#!/bin/bash
set -eu
umask 077
case "$(hostname | tr '[:upper:]' '[:lower:]')" in c.62038702) ;; *) exit 64;; esac
test "$(date -u +%s)" -lt 1796442900 || exit 75
r=/workspace/nox
d="$r/state/nox-status-site"
install -d -m 700 "$d"
test "$(realpath "$d")" = "$d" && test -O "$d" || exit 78
tmp=$(mktemp "$d/.status.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
cat > "$tmp" <<'PY'
import datetime as dt, html, json, os, stat
import http.server
from pathlib import Path
REPORTS=Path('/workspace/nox/control_reports')
NAME='NOX-K1-download-489.json'
INV='NOX-K1-missing-models-487.json'
REASON={'swap_enabled':'Включён swap','inventory_expired':'Нужна новая сверка весов',
        'verified_tmpfs_required':'Не подтверждено хранилище в RAM','preflight_incomplete':'Не пройдена предварительная проверка'}
STATUS={'downloading':'Загрузка идёт','finished':'Попытка завершена','hold':'Загрузка остановлена проверкой','unknown':'Отчёта пока нет'}
def read(name):
    try:
        p=REPORTS/name
        if p.resolve()!=p:return {}
        fd=os.open(p,os.O_NOFOLLOW|os.O_NONBLOCK|os.O_RDONLY)
        with os.fdopen(fd,'rb') as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):return {}
            b=f.read(1048577)
        x=json.loads(b) if len(b)<=1048576 else None
        return x if isinstance(x,dict) else {}
    except (OSError,ValueError,TypeError):
        return {}
def snapshot():
    rc=read(NAME); inv=read(INV)
    missing={x['alias'] for x in inv.get('items',[]) if isinstance(x,dict) and isinstance(x.get('alias'),str)}
    verified={x['alias'] for x in rc.get('rows',[]) if isinstance(x,dict) and isinstance(x.get('alias'),str) and x.get('status')=='verified_weight_only'}
    try:
        at=dt.datetime.fromisoformat(rc.get('checked_at','').replace('Z','+00:00')).astimezone(dt.timezone.utc)
        now=dt.datetime.now(dt.timezone.utc)
        if at>now+dt.timedelta(seconds=5):raise ValueError()
        stale=(now-at).total_seconds()>120
    except (ValueError,TypeError,AttributeError):
        at=None;stale=True
    count=rc.get('selected_workers')
    return dict(status=rc.get('status') if rc.get('status') in STATUS else 'unknown',
      reason=rc.get('reason') if rc.get('reason') in REASON else None,
      observed_at=at.isoformat() if at else None,stale=stale,
      workers=count if type(count) is int and 0<=count<=100 else None,
      remaining=len(missing-verified) if isinstance(inv.get('items'),list) else None)
def page(p):
    def val(v):return html.escape(str(v)) if v is not None else 'Нет данных'
    at=val(p['observed_at'])
    return ("""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="30"><title>NOX · Статус загрузки</title><style>
    *{box-sizing:border-box}body{margin:0;background:#131821;color:#eef3f8;font:16px/1.5 system-ui,sans-serif}
    main{max-width:760px;margin:auto;padding:clamp(20px,7vw,72px) 24px}header{color:#74dfcf;letter-spacing:.14em;font-size:13px;font-weight:650}
    h1{font-size:clamp(32px,6vw,52px);line-height:1.04;margin:16px 0 20px}.meta{color:#a7bacb}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:32px 0}
    article{background:#1d2733;border:1px solid #334354;border-radius:16px;padding:18px}strong{font-size:22px;display:block;margin-top:8px}.warn{color:#ffd08c}a{color:#74dfcf}</style></head>
    <body><main><header>NOX · ОТЧЁТ</header><h1>Статус загрузки</h1>"""
    +f'<p class="meta">Отчёт NOX: <time>{at}</time></p>'
    +('<p class="warn">Свежего отчёта нет. Ниже последние известные данные.</p>' if p['stale'] else '')
    +f'<section class="cards"><article>Загрузка<strong>{val(STATUS[p["status"]])}</strong></article><article>Потоки в отчёте<strong>{val(p["workers"])}</strong></article><article>Осталось подтвердить<strong>{val(p["remaining"])}</strong></article></section>'
    +(f'<p>{val(REASON[p["reason"]])}</p>' if p['reason'] else '')
    +'<p class="meta">Страница перечитывает отчёт каждые 30 секунд. <a href="/latest.json">JSON</a></p></main></body></html>').encode()
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def answer(self):
        if self.path=='/healthz':return 200,'text/plain',b'ok\n'
        if self.path not in ('/','/latest.json'):return 404,'text/plain',b'not found\n'
        p=snapshot()
        return (200,'text/html; charset=utf-8',page(p)) if self.path=='/' else (200,'application/json',json.dumps(p,allow_nan=False).encode())
    def do_GET(self):
        rc,kind,b=self.answer()
        self.send_response(rc)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(b)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        if self.command!='HEAD':self.wfile.write(b)
    do_HEAD=do_GET
if __name__=='__main__':
    http.server.ThreadingHTTPServer(('127.0.0.1',8793), Handler).serve_forever()
PY
py=$(command -v python3)
"$py" -I -B -c 'import sys; compile(open(sys.argv[1],"rb").read(),sys.argv[1],"exec")' "$tmp"
path="$d/status.py"
if test -f "$path"; then cmp -s "$tmp" "$path" || exit 78; else mv -T -- "$tmp" "$path"; fi
conf=/etc/supervisor/conf.d/nox_status_site.conf
if test ! -e "$conf"; then
    "$py" -I -B -c 'import socket; s=socket.socket();s.bind(("127.0.0.1",8793))'
    p=$(mktemp /etc/supervisor/conf.d/.status-site.XXXXXX)
    trap 'rm -f -- "$tmp" "$p"' EXIT
    cat > "$p" <<EOF
[program:nox_status_site]
command=$py -I -B $path
directory=$d
autostart=true
autorestart=true
startsecs=1
stdout_logfile=$d/site.log
stdout_logfile_maxbytes=64KB
stdout_logfile_backups=0
redirect_stderr=true
EOF
    ln -- "$p" "$conf"
    timeout 12s supervisorctl reread
    timeout 12s supervisorctl add nox_status_site
fi
timeout 8s curl --noproxy '*' -fsS --retry 2 --retry-connrefused http://127.0.0.1:8793/healthz
