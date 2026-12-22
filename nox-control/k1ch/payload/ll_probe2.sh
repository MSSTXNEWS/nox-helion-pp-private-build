#!/bin/bash
# live_loop: разведка 2, только чтение (без содержимого памяти и без значений секретов)
cd /workspace/nox/web/pkg/server || exit 1
echo "== hits"; grep -nE "full_cascade|core_ok|\"core\"|\[.core.\]|backend *= *\"|backend=\"|def turn|def run|def _turn|def run_turn|foreground_cascade|_FGC\.|NOX_NATIVE|native_selected *=|CORE *=" chat_core.py web_server.py | cut -c1-200
echo "== health()"; sed -n '20,56p;133,200p' chat_core.py
echo "== _turn"; n=$(grep -n "def _turn" web_server.py | head -1 | cut -d: -f1); sed -n "${n},$((n+45))p" web_server.py | cut -c1-200
cd /workspace/nox
python3 - <<'PY'
import sqlite3,json,os,glob
db="state/memory/s03_unified_mind.sqlite"
print("== S03",os.path.getsize(db))
c=sqlite3.connect("file:%s?mode=ro"%db,uri=True,timeout=3)
t=[r[0] for r in c.execute("select name from sqlite_master where type='table'")]
print("tables",len(t))
import re
k=[x for x in t if re.search(r"fact|goal|promise|oath|commit|scar|frame|biograph|episod|axis|axes|affect|body|identity|constitution|task|deadline",x,re.I)]
for x in k[:45]:
    try: n=c.execute('select count(*) from "%s"'%x).fetchone()[0]
    except Exception as e: n=str(e)[:30]
    print(x,n,[r[1] for r in c.execute('pragma table_info("%s")'%x)])
for f in ("state/restic_dr_last_verify.json",):
    print("==",f,open(f).read()[:600])
try: print("== body_state keys",{k:type(v).__name__ for k,v in json.load(open("state/body_state.json")).items()})
except Exception as e: print("body_state",repr(e))
print("== stop",[p for p in ("/run/nox/STOP","/workspace/nox/STOP","/workspace/nox/channel/STOP","/workspace/nox/state/STOP") if os.path.lexists(p)])
print("== site cfg",[p for p in glob.glob("config/*cascade*")+glob.glob("state/*cascade*")])
PY
